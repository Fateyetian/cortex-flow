"""
通过 Semantic Scholar API 补齐 arxiv ID
用法：python enrich_arxiv_ids.py [--limit N] [--dry-run]
"""
import json
import re
import sys
import time
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import review_queue as rq

S2_MATCH = "https://api.semanticscholar.org/graph/v1/paper/search/match"
HEADERS = {"User-Agent": "ResearchBot/1.0 (mailto:research@example.com)"}


def search_s2(title: str) -> dict | None | str:
    """Search Semantic Scholar by title, return paper data, None if not found, 'rate_limited' if 429"""
    clean = re.sub(r'[^\w\s-]', ' ', title)[:250]
    query = urllib.parse.quote(clean)
    url = f"{S2_MATCH}?query={query}&fields=externalIds"

    try:
        req = urllib.request.Request(url, headers=HEADERS)
        resp = urllib.request.urlopen(req, timeout=15)
        data = json.loads(resp.read())
        if data.get("data"):
            return data["data"][0]
    except urllib.error.HTTPError as e:
        if e.code == 429:
            return "rate_limited"
        # Other HTTP errors (403, 404, etc.) -> skip
        return None
    except Exception:
        pass
    return None


def _apply_updates(updates: dict):
    """Batch-apply updates to review queue in a single file rewrite"""
    items = rq._read_all()
    updated = 0
    for item in items:
        if item["id"] in updates:
            item.update(updates[item["id"]])
            updated += 1
    rq._write_all(items)
    print(f"    [batch-wrote {updated} updates]")


def enrich_arxiv_ids(limit: int = None, dry_run: bool = False):
    pending = rq.list_queue("pending")
    need_arxiv = [i for i in pending if not i.get("arxiv_id")]

    if limit:
        need_arxiv = need_arxiv[:limit]

    total = len(need_arxiv)
    print(f"Papers needing arxiv ID: {total}")

    found = 0
    not_found = 0
    errors = 0

    # Collect all updates and apply in batches to avoid repeated _write_all()
    updates = {}
    rate_limit_hits = 0

    for idx, item in enumerate(need_arxiv):
        title = item["title"]
        result = search_s2(title)

        if result == "rate_limited":
            rate_limit_hits += 1
            wait = min(rate_limit_hits * 10, 120)
            print(f"  Rate limited! Waiting {wait}s... ({idx}/{total}, found: {found})")
            time.sleep(wait)
            result = search_s2(title)
            if result == "rate_limited":
                print(f"  Still rate limited, skipping ahead...")
                errors += 1
                not_found += 1
                time.sleep(5)
                continue
            rate_limit_hits = 0

        if result is None:
            errors += 1
            not_found += 1
        elif not result.get("externalIds") or "ArXiv" not in result.get("externalIds", {}):
            not_found += 1
        else:
            rate_limit_hits = max(0, rate_limit_hits - 1)
            arxiv_id = result["externalIds"]["ArXiv"]
            found += 1
            if found % 20 == 0:
                print(f"  {title[:70]} -> {arxiv_id}")

            updates[item["id"]] = {"arxiv_id": arxiv_id, "url": f"https://arxiv.org/abs/{arxiv_id}"}

            # Batch-apply updates every 200 found papers to reduce file rewrites
            if len(updates) >= 200 and not dry_run:
                _apply_updates(updates)
                updates.clear()

        if (idx + 1) % 100 == 0:
            pct = (idx + 1) / total * 100
            print(f"  {idx + 1}/{total} ({pct:.0f}%) — found: {found}, not_found: {not_found}, errors: {errors}")

        time.sleep(3.5)

    # Apply remaining updates
    if updates and not dry_run:
        _apply_updates(updates)

    print(f"\nDone: {found} arxiv IDs found, {not_found} not found, {errors} S2 errors, {total} total")

    pending = rq.list_queue("pending")
    has_arxiv = sum(1 for i in pending if i.get("arxiv_id"))
    print(f"Queue: {has_arxiv}/{len(pending)} with arxiv IDs")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="Max papers to process")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    enrich_arxiv_ids(limit=args.limit, dry_run=args.dry_run)
