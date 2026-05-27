"""
队列元数据补齐：通过 arxiv API 搜索标题，获取摘要、作者、arxiv ID
用法：python enrich_queue.py [--limit N] [--batch-size N]
"""
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import review_queue as rq

ARXIV_API = "http://export.arxiv.org/api/query"
HEADERS = {"User-Agent": "ResearchBot/1.0 (mailto:research@example.com)"}
PROXY = "http://127.0.0.1:7890"


def _get_opener():
    """Create a URL opener with proxy if available"""
    proxy_handler = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
    return urllib.request.build_opener(proxy_handler)


def search_arxiv(title: str, max_results: int = 3) -> list[dict]:
    """Search arxiv by title, return matches with metadata"""
    clean_title = re.sub(r'[^\w\s-]', ' ', title)[:200]
    query = f'ti:"{clean_title}"'
    params = urllib.parse.urlencode({
        "search_query": query,
        "max_results": max_results,
        "sortBy": "relevance",
    })
    url = f"{ARXIV_API}?{params}"
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        resp = _get_opener().open(req, timeout=30)
        root = ET.fromstring(resp.read())
        ns = {"a": "http://www.w3.org/2005/Atom"}
        results = []
        for entry in root.findall("a:entry", ns):
            title_elem = entry.find("a:title", ns)
            summary_elem = entry.find("a:summary", ns)
            id_elem = entry.find("a:id", ns)
            published_elem = entry.find("a:published", ns)
            results.append({
                "title": (title_elem.text or "").strip().replace("\n", " "),
                "abstract": (summary_elem.text or "").strip().replace("\n", " "),
                "arxiv_id": (id_elem.text or "").split("/")[-1] if id_elem is not None else "",
                "authors": ", ".join(
                    (a.find("a:name", ns).text or "")
                    for a in entry.findall("a:author", ns)[:8]
                ),
                "published": (published_elem.text or "")[:10] if published_elem is not None else "",
            })
        return results
    except Exception:
        return []


def title_similarity(t1: str, t2: str) -> float:
    """Simple word overlap similarity"""
    w1 = set(re.sub(r'[^\w\s]', '', t1.lower()).split())
    w2 = set(re.sub(r'[^\w\s]', '', t2.lower()).split())
    if not w2:
        return 0
    return len(w1 & w2) / len(w2)


def enrich_papers(limit: int = None, batch_size: int = 20, dry_run: bool = False):
    """批量补齐队列中缺少元数据的论文"""
    pending = rq.list_queue("pending")
    need_enrich = [i for i in pending if not i.get("arxiv_id") or len(i.get("abstract", "")) < 150]

    if limit:
        need_enrich = need_enrich[:limit]

    total = len(need_enrich)
    print(f"Papers needing enrichment: {total}/{len(pending)}")

    enriched = 0
    not_found = 0

    for idx, item in enumerate(need_enrich):
        title = item["title"]

        results = search_arxiv(title)
        if not results:
            not_found += 1
            continue

        # Find best match by title similarity
        best = max(results, key=lambda r: title_similarity(title, r["title"]))
        sim = title_similarity(title, best["title"])

        if sim < 0.3:
            not_found += 1
            continue

        if dry_run:
            print(f"  [{sim:.2f}] {title[:60]} -> {best['arxiv_id']}")
        else:
            # Update the queue item
            updated = dict(item)
            updated["abstract"] = best["abstract"]
            updated["arxiv_id"] = best["arxiv_id"]
            updated["authors"] = best["authors"]
            updated["url"] = f"https://arxiv.org/abs/{best['arxiv_id']}"
            if not updated.get("published") or len(updated.get("published", "")) < 4:
                updated["published"] = best["published"]
            # Update score: placeholder 5.5 -> 6.0 to indicate metadata is real
            if updated.get("score") == 5.5:
                updated["score"] = 6.0

            rq.update_item(item["id"], updated)

        enriched += 1

        if (idx + 1) % batch_size == 0:
            print(f"  Progress: {idx + 1}/{total} ({enriched} enriched, {not_found} not found)")
            time.sleep(3)  # Rate limit

        time.sleep(0.3)  # arxiv rate limit

    print(f"\nDone: {enriched} enriched, {not_found} not found, {total} total")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="Max papers to process")
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    enrich_papers(limit=args.limit, batch_size=args.batch_size, dry_run=args.dry_run)
