"""
HuggingFace Papers Trending 追踪
来源：https://huggingface.co/papers/trending
与 hf_tracker.py 不同：trending 页面是精选热门，不再做评分过滤（社区已筛选），
但仍做去重和三域匹配标注。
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

HF_TRENDING_URL = "https://huggingface.co/papers/trending"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ResearchBot/1.0)"}


def fetch_trending_papers() -> list[dict]:
    """抓取 HF Trending 页面，提取论文列表"""
    try:
        resp = requests.get(HF_TRENDING_URL, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        html = resp.text
    except Exception as e:
        return []

    papers = []
    # 匹配 /papers/<arxiv_id> 链接
    arxiv_ids = list(dict.fromkeys(re.findall(r'/papers/([\d]+\.[\d]+)', html)))
    for aid in arxiv_ids[:30]:
        papers.append({"arxiv_id": aid, "upvotes": 0})
    return papers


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
    papers = fetch_trending_papers()
    results = {"source": "huggingface_trending", "new": [], "skipped": 0, "total": len(papers)}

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

        # 匹配最相关域（trending 降低门槛到 5.0）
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
            "tags": (best_result or {}).get("tags", []) + ["hf_trending"],
            "quality_score": best_score,
        }
        path = wiki_writer.write_paper(meta, abstract, "huggingface_trending")
        deduplicator.record(
            fragment_id=meta["id"], content_hash=content_hash,
            ftype="paper", domain=meta["domain"], title=title,
            url=url, source="huggingface_trending",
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
