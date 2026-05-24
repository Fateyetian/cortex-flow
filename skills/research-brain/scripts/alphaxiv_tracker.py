"""
alphaXiv 追踪器
来源：https://www.alphaxiv.org/
alphaXiv 是 arxiv 的社区讨论/热门发现层，提取被讨论的论文。
"""
import hashlib
import json
import re
import time
from datetime import datetime

import requests

import scorer
import wiki_writer
import deduplicator
from config import RESEARCH_DOMAINS

ALPHAXIV_URL = "https://www.alphaxiv.org/"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ResearchBot/1.0)"}


def fetch_papers() -> list[dict]:
    """抓取 alphaXiv 首页，提取 arxiv 论文 ID"""
    try:
        resp = requests.get(ALPHAXIV_URL, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        html = resp.text
    except Exception:
        return []

    # alphaxiv 图片 URL: paper-assets.alphaxiv.org/image/<arxiv_id>v<n>.png
    ids = list(dict.fromkeys(
        re.findall(r'paper-assets\.alphaxiv\.org/image/([\d]{4}\.[\d]{4,6})v\d+', html)
        + re.findall(r'/paper/([\d]{4}\.[\d]{4,6})', html)
        + re.findall(r'arxiv\.org/abs/([\d]{4}\.[\d]{4,6})', html)
    ))
    return [{"arxiv_id": aid} for aid in ids[:40]]


def fetch_arxiv_detail(arxiv_id: str) -> dict:
    try:
        import arxiv as arxiv_lib
        client = arxiv_lib.Client()
        results = list(client.results(arxiv_lib.Search(id_list=[arxiv_id])))
        if results:
            p = results[0]
            return {
                "title": p.title,
                "abstract": p.summary.replace("\n", " "),
                "authors": ", ".join(a.name for a in p.authors[:5]),
                "published": p.published.strftime("%Y-%m-%d") if p.published else "",
            }
    except Exception:
        pass
    return {}


def run() -> dict:
    papers = fetch_papers()
    results = {"source": "alphaxiv", "new": [], "skipped": 0, "total": len(papers)}

    for p in papers:
        arxiv_id = p["arxiv_id"]
        detail = fetch_arxiv_detail(arxiv_id)
        if not detail:
            results["skipped"] += 1
            continue

        title = detail["title"]
        abstract = detail["abstract"]
        content_hash = hashlib.sha256(abstract.encode()).hexdigest()

        if deduplicator.is_duplicate(content_hash):
            results["skipped"] += 1
            continue

        best_domain, best_result, best_score = None, None, 5.0
        for domain in RESEARCH_DOMAINS:
            result = scorer.score_paper(title, abstract, domain)
            if result["score"] > best_score:
                best_score = result["score"]
                best_domain = domain
                best_result = result

        url = f"https://arxiv.org/abs/{arxiv_id}"
        meta = {
            "id": content_hash[:16],
            "type": "paper",
            "domain": best_domain or "agentic_rl",
            "title": title,
            "authors": detail.get("authors", ""),
            "arxiv_id": arxiv_id,
            "url": url,
            "published": detail.get("published", ""),
            "abstract": (best_result or {}).get("contribution", "") or abstract[:200],
            "contribution": (best_result or {}).get("contribution", ""),
            "tags": (best_result or {}).get("tags", []) + ["alphaxiv"],
            "quality_score": best_score,
        }
        wiki_writer.write_paper(meta, abstract, "alphaxiv")
        deduplicator.record(
            fragment_id=meta["id"], content_hash=content_hash,
            ftype="paper", domain=meta["domain"], title=title,
            url=url, source="alphaxiv",
            created_at=datetime.now().isoformat(),
        )
        results["new"].append({
            "title": title, "domain": meta["domain"],
            "score": best_score, "status": "ok",
            "contribution": meta["contribution"],
        })
        time.sleep(0.3)

    return results


if __name__ == "__main__":
    r = run()
    print(json.dumps(r, ensure_ascii=False, indent=2))
