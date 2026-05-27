"""
通过 OpenAlex API 补齐 arxiv ID 和摘要（免费，慷慨速率限制）
用法：python enrich_openalex.py [--limit N] [--dry-run]
"""
import json
import re
import sys
import time
import urllib.request
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import review_queue as rq

OPENALEX_API = "https://api.openalex.org/works"
HEADERS = {"User-Agent": "ResearchBot/1.0 (mailto:research@example.com)"}


def search_openalex(title: str) -> dict | None:
    """Search OpenAlex by title, return work data or None"""
    clean = re.sub(r'[^\w\s-]', ' ', title)[:200]
    query = urllib.parse.quote(clean)
    url = f"{OPENALEX_API}?filter=title.search:{query}&select=title,abstract_inverted_index,primary_location,ids&per_page=3"

    try:
        req = urllib.request.Request(url, headers=HEADERS)
        resp = urllib.request.urlopen(req, timeout=15)
        data = json.loads(resp.read())
        results = data.get("results", [])
        if results:
            return results[0]
    except Exception:
        pass
    return None


def reconstruct_abstract(inverted_index: dict | None) -> str:
    """Reconstruct abstract text from OpenAlex inverted index"""
    if not inverted_index:
        return ""
    # Sort words by their first position
    word_positions = []
    for word, positions in inverted_index.items():
        if positions:
            word_positions.append((word, positions[0]))
    word_positions.sort(key=lambda x: x[1])
    return " ".join(w for w, _ in word_positions)


def extract_arxiv_id(work: dict) -> str:
    """Extract arxiv ID from OpenAlex work data"""
    ids = work.get("ids", {})

    # Check DOI for arxiv prefix
    doi = ids.get("doi", "")
    doi = doi.split("https://doi.org/")[-1]
    m = re.search(r"arxiv[./](\d{4}\.\d{4,6})", doi, re.IGNORECASE)
    if m:
        return m.group(1)

    # Check landing page URL
    loc = work.get("primary_location", {}) or {}
    landing = loc.get("landing_page_url", "") or ""
    m = re.search(r"arxiv\.org/abs/([\d]{4}\.[\d]{4,6})", landing)
    if m:
        return m.group(1)

    # Check openalex ID
    oaid = ids.get("openalex", "")
    m = re.search(r"arxiv[./](\d{4}\.\d{4,6})", oaid, re.IGNORECASE)
    if m:
        return m.group(1)

    return ""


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
    print(f"    [batch-wrote {updated} updates]")


def enrich(limit: int = None, dry_run: bool = False):
    pending = rq.list_queue("pending")

    # Prioritize papers without arxiv ID, then those with short abstracts
    need_enrich = []
    for i in pending:
        has_arxiv = bool(i.get("arxiv_id"))
        has_good_abstract = len(i.get("abstract", "")) > 200
        if not has_arxiv or not has_good_abstract:
            need_enrich.append(i)

    # Sort: no arxiv first, then short abstract
    need_enrich.sort(key=lambda i: (0 if i.get("arxiv_id") else 0, len(i.get("abstract", ""))))

    if limit:
        need_enrich = need_enrich[:limit]

    total = len(need_enrich)
    print(f"Papers needing enrichment: {total}")

    found_arxiv = 0
    found_abstract = 0
    not_found = 0
    updates = {}

    for idx, item in enumerate(need_enrich):
        title = item["title"]
        result = search_openalex(title)

        if not result:
            not_found += 1
        else:
            # Check title match
            oa_title = result.get("title", "")
            sim = title_similarity(title, oa_title)
            if sim < 0.35:
                not_found += 1
            else:
                arxiv_id = extract_arxiv_id(result)
                abstract = reconstruct_abstract(result.get("abstract_inverted_index"))

                upd = {}
                if arxiv_id and not item.get("arxiv_id"):
                    upd["arxiv_id"] = arxiv_id
                    upd["url"] = f"https://arxiv.org/abs/{arxiv_id}"
                    found_arxiv += 1

                if abstract and len(abstract) > len(item.get("abstract", "")):
                    upd["abstract"] = abstract
                    found_abstract += 1

                if upd:
                    updates[item["id"]] = upd
                    if found_arxiv % 10 == 0 and arxiv_id:
                        print(f"  [{sim:.2f}] {title[:60]} -> {arxiv_id} (abs:{len(abstract)})")

        # Batch-apply every 200
        if len(updates) >= 200 and not dry_run:
            _apply_updates(updates)
            updates.clear()

        if (idx + 1) % 100 == 0:
            pct = (idx + 1) / total * 100
            print(f"  {idx + 1}/{total} ({pct:.0f}%) — arxiv:{found_arxiv}, abs:{found_abstract}, miss:{not_found}")

        # OpenAlex allows 10 req/s without key; 0.5s = 2 req/s is safe
        time.sleep(0.5)

    if updates and not dry_run:
        _apply_updates(updates)

    print(f"\nDone: {found_arxiv} arxiv IDs, {found_abstract} abstracts, {not_found} not found, {total} total")

    pending = rq.list_queue("pending")
    has_arxiv = sum(1 for i in pending if i.get("arxiv_id"))
    has_abs = sum(1 for i in pending if i.get("abstract") and len(i.get("abstract", "")) > 200)
    print(f"Queue: {has_arxiv}/{len(pending)} arxiv, {has_abs} good abstracts")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="Max papers to process")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    enrich(limit=args.limit, dry_run=args.dry_run)
