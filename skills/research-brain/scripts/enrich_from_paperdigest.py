"""
从 PaperDigest highlights 页面补齐作者和亮点摘要
用法：python enrich_from_paperdigest.py [--dry-run]
"""
import re
import sys
import urllib.request
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import review_queue as rq

PROXY = "http://127.0.0.1:7890"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ResearchBot/1.0)"}

CONF_PAGES = [
    ("icml", 2026, "05"),
    ("aaai", 2026, "01"),
    ("neurips", 2025, "11"),
    ("emnlp", 2025, "11"),
]

def _opener(use_proxy=True):
    if use_proxy:
        proxy_handler = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
        return urllib.request.build_opener(proxy_handler)
    return urllib.request.build_opener()


def fetch_page(conf: str, year: int, month: str) -> str:
    url = f"https://www.paperdigest.org/{year}/{month}/{conf}-{year}-papers-highlights/"
    # Try direct first, then proxy
    for use_proxy in (False, True):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            resp = _opener(use_proxy).open(req, timeout=30)
            if resp.getcode() == 200:
                return resp.read().decode("utf-8", errors="replace")
        except Exception:
            continue
    return ""


def extract_details(html: str) -> dict:
    """Extract paper_id -> {authors, highlight} mapping from highlights page"""
    # Each row: <tr><td>N</td><td><a href=...paper_id=XXX><b>Title</b></a>...<i><u>Highlight</u>: text</i></td><td>Author1; Author2;</td></tr>
    result = {}

    # Split into rows
    rows = re.findall(r'<tr>\s*<td>(\d+)</td>(.*?)</tr>', html, re.S)

    for num, row_content in rows:
        # Extract paper_id
        pid_match = re.search(r'paper_id=([^">\s]+)', row_content)
        if not pid_match:
            continue
        pid = pid_match.group(1)

        # Extract highlight text (text after <u>Highlight</u>:)
        highlight_match = re.search(r'<u>Highlight</u>:\s*(.*?)</i>', row_content, re.S)
        highlight = ""
        if highlight_match:
            highlight = re.sub(r'<[^>]+>', '', highlight_match.group(1)).strip()
            highlight = highlight.replace('&#8217;', "'").replace('&#8216;', "'")
            highlight = highlight.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
            highlight = highlight.replace('**', '')

        # Extract authors: names between <a href=...isearch?...>Name</a>; in the second <td>
        authors_match = re.search(r'<td>(.*?)</td>\s*$', row_content, re.S)
        authors = ""
        if authors_match:
            author_cells = authors_match.group(1)
            author_names = re.findall(r'<a\s+href=[^>]+>([^<]+)</a>', author_cells)
            authors = ", ".join(author_names)

        result[pid] = {"authors": authors, "highlight": highlight[:1000]}

    return result


def fetch_all_pages() -> dict:
    """Fetch all conference pages, return paper_id -> details mapping"""
    all_details = {}
    tried = set()

    for conf, year, month in CONF_PAGES:
        key = (conf, year)
        if key in tried:
            continue

        print(f"Fetching: {conf.upper()} {year} (month {month})...")
        html = fetch_page(conf, year, month)
        if not html:
            print(f"  No page found")
            continue

        details = extract_details(html)
        print(f"  Extracted {len(details)} papers with authors/highlights")
        all_details.update(details)
        tried.add(key)

    return all_details


def enrich_queue(dry_run=False):
    details = fetch_all_pages()
    if not details:
        print("No details extracted!")
        return

    print(f"\nTotal paper details extracted: {len(details)}")

    pending = rq.list_queue("pending")
    updated = 0
    not_found = 0

    for item in pending:
        pid = item.get("url", "").split("paper_id=")[-1] if "paper_id=" in item.get("url", "") else ""
        if not pid:
            # Try to extract from other fields
            continue

        if pid not in details:
            not_found += 1
            continue

        d = details[pid]
        needs_update = False

        if d["authors"] and not item.get("authors"):
            item["authors"] = d["authors"]
            needs_update = True

        if d["highlight"] and (not item.get("abstract") or "Abstract pending" in item.get("abstract", "")):
            item["abstract"] = d["highlight"]
            needs_update = True

        if needs_update:
            updated += 1
            if not dry_run:
                rq.update_item(item["id"], item)

    print(f"Updated: {updated}, Paper ID not matched: {not_found}")

    # Also show how many now have real data
    pending = rq.list_queue("pending")
    has_authors = sum(1 for i in pending if i.get("authors"))
    has_abstract = sum(1 for i in pending if i.get("abstract") and len(i.get("abstract", "")) > 100)
    print(f"Queue state: {has_authors} with authors, {has_abstract} with real abstracts")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    enrich_queue(dry_run=args.dry_run)
