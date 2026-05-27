"""
会议论文批量导入
用法：python conference_tracker.py --conference icml --year 2026
来源：Semantic Scholar API（免费，无需 key）
"""
import argparse
import hashlib
import json
import sys
import time
from datetime import datetime

import requests
import scorer
import wiki_writer
import deduplicator
from config import RESEARCH_DOMAINS

# Semantic Scholar 会议 venue 名称映射
CONFERENCE_MAP = {
    "icml":    ["ICML", "International Conference on Machine Learning"],
    "neurips": ["NeurIPS", "Neural Information Processing Systems"],
    "iclr":    ["ICLR", "International Conference on Learning Representations"],
    "aaai":    ["AAAI"],
    "acl":     ["ACL", "Annual Meeting of the Association for Computational Linguistics"],
    "cvpr":    ["CVPR"],
    "iccv":    ["ICCV"],
}

S2_SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"


def fetch_conference_papers(conference: str, year: int, max_results: int = 200) -> list[dict]:
    """通过 Semantic Scholar 搜索会议论文"""
    venues = CONFERENCE_MAP.get(conference.lower(), [conference.upper()])
    venue_query = " OR ".join(venues)
    query = f"{venue_query} {year}"

    papers = []
    offset = 0
    batch = 100

    while len(papers) < max_results:
        params = {
            "query": query,
            "fields": "title,abstract,authors,year,venue,externalIds",
            "limit": min(batch, max_results - len(papers)),
            "offset": offset,
        }
        try:
            resp = requests.get(S2_SEARCH_URL, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            break

        batch_papers = data.get("data", [])
        if not batch_papers:
            break

        for p in batch_papers:
            if p.get("year") != year:
                continue
            venue = (p.get("venue") or "").lower()
            if not any(v.lower() in venue for v in venues):
                continue
            papers.append(p)

        offset += len(batch_papers)
        if len(batch_papers) < batch:
            break
        time.sleep(1)  # S2 rate limit

    return papers


def run(conference: str, year: int, stage: str = "ingest") -> dict:
    source_tag = f"conference:{conference}:{year}"
    papers = fetch_conference_papers(conference, year)
    results = {
        "source": source_tag,
        "conference": conference.upper(),
        "year": year,
        "total_fetched": len(papers),
        "new": [], "filtered": 0,
    }

    for p in papers:
        title = p.get("title", "")
        abstract = p.get("abstract", "") or ""
        if not abstract:
            continue

        content_hash = hashlib.sha256(abstract.encode()).hexdigest()
        if deduplicator.is_duplicate(content_hash):
            continue

        arxiv_id = (p.get("externalIds") or {}).get("ArXiv", "")
        url = f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else ""

        # 找最相关域
        best_domain, best_result, best_score = None, None, 5.5
        for domain in RESEARCH_DOMAINS:
            result = scorer.score_paper(title, abstract, domain)
            if result["score"] > best_score:
                best_score = result["score"]
                best_domain = domain
                best_result = result

        if best_result:
            authors = ", ".join(
                a.get("name", "") for a in (p.get("authors") or [])[:5]
            )

            if stage == "review":
                import review_queue as rq
                item = {
                    "title": title,
                    "abstract": abstract,
                    "score": best_score,
                    "domain": best_domain,
                    "source": source_tag,
                    "url": url or f"https://www.semanticscholar.org/paper/{p.get('paperId', '')}",
                    "arxiv_id": arxiv_id,
                    "authors": authors,
                    "published": str(year),
                    "tags": best_result.get("tags", []) + [conference.upper(), str(year)],
                    "reason": best_result.get("reason", ""),
                }
                rq.add(item)
                results["new"].append({
                    "title": title, "domain": best_domain,
                    "score": best_score, "queued": True,
                })
            else:
                meta = {
                    "id": content_hash[:16],
                    "type": "paper",
                    "domain": best_domain,
                    "title": title,
                    "title_zh": best_result.get("title_zh", ""),
                    "authors": authors,
                    "arxiv_id": arxiv_id,
                    "url": url or f"https://www.semanticscholar.org/paper/{p.get('paperId', '')}",
                    "published": str(year),
                    "abstract": best_result.get("contribution", "") or abstract[:200],
                    "contribution": best_result.get("contribution", ""),
                    "tags": best_result.get("tags", []) + [conference.upper(), str(year)],
                    "quality_score": best_score,
                    "analysis_a": best_result.get("analysis_a", {}),
                    "analysis_b": best_result.get("analysis_b"),
                }
                path = wiki_writer.write_paper(meta, abstract, source_tag)
                deduplicator.record(
                    fragment_id=meta["id"],
                    content_hash=content_hash,
                    ftype="paper",
                    domain=best_domain,
                    title=title,
                    url=meta["url"],
                    source=source_tag,
                    created_at=datetime.now().isoformat(),
                )
                results["new"].append({
                    "title": title, "domain": best_domain,
                    "score": best_score, "path": str(path),
                })
        else:
            results["filtered"] += 1

        time.sleep(0.2)  # 避免过快

    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--conference", required=True, help="icml|neurips|iclr|aaai|acl|cvpr")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--stage", choices=["ingest", "review"], default="ingest",
                        help="ingest=直接入库, review=写入审查队列")
    args = parser.parse_args()
    r = run(args.conference, args.year, stage=args.stage)
    print(json.dumps(r, ensure_ascii=False, indent=2))
