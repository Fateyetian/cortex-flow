"""
通过 arxiv API 补齐摘要和 arxiv ID
- 有 arxiv ID → 批量 id_list 获取摘要（100篇/请求）
- 无 arxiv ID → 关键词搜索获取 arxiv ID
用法：python enrich_arxiv_final.py [--dry-run]
"""
import re
import sys
import time
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import review_queue as rq

ARXIV_API = "https://export.arxiv.org/api/query"
HEADERS = {"User-Agent": "ResearchBot/1.0 (mailto:research@example.com)"}

STOPS = {
    'with', 'for', 'and', 'the', 'you', 'can', 'from', 'that', 'this', 'your',
    'what', 'how', 'when', 'where', 'which', 'their', 'have', 'been', 'were', 'they',
    'into', 'more', 'also', 'some', 'its', 'not', 'are', 'has', 'had', 'but', 'via',
    'use', 'using', 'new', 'all', 'one', 'two', 'towards', 'based', 'does',
    'will', 'may', 'than', 'over', 'only', 'just', 'very', 'any', 'each', 'both',
    'these', 'those', 'then', 'about', 'such', 'after', 'before', 'other',
    'however', 'between', 'through', 'during', 'under', 'within', 'without',
}


def _arxiv_get(url: str) -> bytes | None:
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        resp = urllib.request.urlopen(req, timeout=20)
        if resp.getcode() == 429:
            return None
        return resp.read()
    except Exception:
        return None


def fetch_by_ids(arxiv_ids: list[str]) -> list[dict]:
    """Batch fetch papers by arxiv IDs (max 100 per call)"""
    id_str = ",".join(arxiv_ids[:100])
    url = f"{ARXIV_API}?id_list={id_str}&max_results=100"
    data = _arxiv_get(url)
    if not data:
        return []
    return _parse_entries(data)


def search_by_title(title: str) -> list[dict]:
    """Search arxiv by title keywords"""
    words = re.sub(r'[^\w\s]', ' ', title).split()
    key_words = [w.lower() for w in words if w.lower() not in STOPS and len(w) > 3][:4]
    if len(key_words) < 2:
        key_words = [w.lower() for w in words if len(w) > 3][:4]
    if len(key_words) < 2:
        return []

    query = '+AND+'.join(f'all:{urllib.parse.quote(w)}' for w in key_words)
    url = f"{ARXIV_API}?search_query={query}&max_results=3&sortBy=relevance"
    data = _arxiv_get(url)
    if not data:
        return []
    return _parse_entries(data)


def _parse_entries(xml_data: bytes) -> list[dict]:
    root = ET.fromstring(xml_data)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    results = []
    for entry in root.findall("a:entry", ns):
        title_elem = entry.find("a:title", ns)
        summary_elem = entry.find("a:summary", ns)
        id_elem = entry.find("a:id", ns)
        published_elem = entry.find("a:published", ns)
        arxiv_id = (id_elem.text or "").split("/")[-1].split("v")[0] if id_elem is not None else ""
        results.append({
            "title": (title_elem.text or "").strip().replace("\n", " "),
            "abstract": (summary_elem.text or "").strip().replace("\n", " "),
            "arxiv_id": arxiv_id,
            "authors": ", ".join(
                (a.find("a:name", ns).text or "")
                for a in entry.findall("a:author", ns)[:10]
            ),
            "published": (published_elem.text or "")[:10] if published_elem is not None else "",
        })
    return results


def title_similarity(t1: str, t2: str) -> float:
    w1 = set(re.sub(r'[^\w\s]', '', t1.lower()).split())
    w2 = set(re.sub(r'[^\w\s]', '', t2.lower()).split())
    if not w2:
        return 0
    return len(w1 & w2) / len(w2)


def _apply_updates(updates: dict):
    items = rq._read_all()
    updated = 0
    for item in items:
        if item["id"] in updates:
            item.update(updates[item["id"]])
            updated += 1
    rq._write_all(items)
    return updated


def enrich(dry_run: bool = False):
    pending = rq.list_queue("pending")

    has_arxiv = [i for i in pending if i.get("arxiv_id")]
    no_arxiv = [i for i in pending if not i.get("arxiv_id")]
    need_abstract = [i for i in has_arxiv if len(i.get("abstract", "")) < 200]
    need_arxiv_id = no_arxiv

    print(f"Papers with arxiv ID needing abstract: {len(need_abstract)}")
    print(f"Papers without arxiv ID: {len(need_arxiv_id)}")
    print()

    updates = {}
    found_abs = 0
    found_arxiv = 0

    # ── Phase 1: Batch fetch abstracts for papers with arxiv IDs ──
    if need_abstract:
        print("=== Phase 1: Batch abstract fetch ===")
        arxiv_ids = [i["arxiv_id"] for i in need_abstract]
        batches = [arxiv_ids[i:i+100] for i in range(0, len(arxiv_ids), 100)]
        print(f"  {len(batches)} batches of up to 100 IDs each")

        for bi, batch in enumerate(batches):
            results = fetch_by_ids(batch)
            if not results:
                print(f"  Batch {bi+1}/{len(batches)}: RATE LIMITED, skipping")
                continue

            # Map by arxiv_id
            result_map = {}
            for r in results:
                result_map[r["arxiv_id"]] = r

            for item in need_abstract:
                aid = item.get("arxiv_id", "")
                if aid in result_map:
                    r = result_map[aid]
                    if len(r.get("abstract", "")) > len(item.get("abstract", "")):
                        upd = {"abstract": r["abstract"]}
                        if r.get("authors") and (not item.get("authors") or len(r["authors"]) > len(item.get("authors", ""))):
                            upd["authors"] = r["authors"]
                        if not item.get("published") or len(str(item.get("published", ""))) < 8:
                            upd["published"] = r.get("published", "")
                        updates[item["id"]] = upd
                        found_abs += 1

            # Apply batch updates
            if len(updates) >= 200 and not dry_run:
                n = _apply_updates(updates)
                print(f"  Batch {bi+1}/{len(batches)}: {n} updates written")
                updates.clear()

            print(f"  Batch {bi+1}/{len(batches)}: {found_abs} abstracts found so far")
            time.sleep(3.0)  # arxiv rate limit

        if updates and not dry_run:
            _apply_updates(updates)
            updates.clear()

        print(f"  Phase 1 done: {found_abs} abstracts enriched\n")

    # ── Phase 2: Search arxiv by title for papers without arxiv IDs ──
    if need_arxiv_id:
        print(f"=== Phase 2: Title search for {len(need_arxiv_id)} papers ===")
        not_found = 0

        for idx, item in enumerate(need_arxiv_id):
            results = search_by_title(item["title"])

            if not results:
                not_found += 1
            else:
                best = max(results, key=lambda r: title_similarity(item["title"], r["title"]))
                sim = title_similarity(item["title"], best["title"])
                if sim < 0.35:
                    not_found += 1
                else:
                    upd = {
                        "arxiv_id": best["arxiv_id"],
                        "url": f"https://arxiv.org/abs/{best['arxiv_id']}",
                    }
                    if len(best.get("abstract", "")) > len(item.get("abstract", "")):
                        upd["abstract"] = best["abstract"]
                    if best.get("authors") and (not item.get("authors") or len(best["authors"]) > len(item.get("authors", ""))):
                        upd["authors"] = best["authors"]
                    if not item.get("published") or len(str(item.get("published", ""))) < 8:
                        upd["published"] = best.get("published", "")

                    updates[item["id"]] = upd
                    found_arxiv += 1
                    if found_arxiv % 20 == 0:
                        print(f"  [{sim:.2f}] {item['title'][:60]} -> {best['arxiv_id']}")

            if len(updates) >= 100 and not dry_run:
                _apply_updates(updates)
                updates.clear()

            if (idx + 1) % 100 == 0:
                print(f"  {idx+1}/{len(need_arxiv_id)} — arxiv:{found_arxiv}, miss:{not_found}")

            time.sleep(3.0)

        if updates and not dry_run:
            _apply_updates(updates)

        print(f"  Phase 2 done: {found_arxiv} arxiv IDs, {not_found} not found\n")

    # Final stats
    pending = rq.list_queue("pending")
    has_arxiv = sum(1 for i in pending if i.get("arxiv_id"))
    has_abs = sum(1 for i in pending if i.get("abstract") and len(i.get("abstract", "")) > 200)
    print(f"Final: {has_arxiv}/{len(pending)} arxiv IDs ({has_arxiv/len(pending)*100:.0f}%), {has_abs} good abstracts ({has_abs/len(pending)*100:.0f}%)")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    enrich(dry_run=args.dry_run)
