"""
arxiv 双轨追踪
--mode personal：按三域关键词精准检索
--mode trending：按 cs.AI/LG/CL 宽泛检索热点
--days N：检索最近 N 天
"""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import arxiv as arxiv_lib
import scorer
import wiki_writer
import deduplicator
import hashlib
from config import RESEARCH_DOMAINS, TRENDING_CONFIG, KNOWLEDGE_BASE, TMP_DIR


def _already_ingested(arxiv_id: str) -> bool:
    """通过 arxiv_id 检查是否已存在于知识库"""
    for domain in RESEARCH_DOMAINS:
        papers_dir = KNOWLEDGE_BASE / domain / "papers"
        if papers_dir.exists():
            for f in papers_dir.glob("*.md"):
                if arxiv_id.replace("/", "") in f.read_text(encoding="utf-8"):
                    return True
    return False


def _queue_paper(paper, domain: str, source: str, score_result: dict) -> dict:
    """将论文写入 review queue（而非直接入库）"""
    import review_queue as rq
    arxiv_id = paper.entry_id.split("/")[-1]
    url = f"https://arxiv.org/abs/{arxiv_id}"
    abstract = paper.summary.replace("\n", " ")
    item = {
        "title": paper.title,
        "abstract": abstract,
        "score": score_result["score"],
        "domain": domain,
        "source": source,
        "url": url,
        "arxiv_id": arxiv_id,
        "authors": ", ".join(a.name for a in paper.authors[:5]),
        "published": paper.published.strftime("%Y-%m-%d") if paper.published else "",
        "tags": score_result.get("tags", []),
        "reason": score_result.get("reason", ""),
    }
    rq.add(item)
    return {"title": paper.title, "score": score_result["score"], "queued": True}


def _ingest_paper(paper, domain: str, source: str, score_result: dict) -> Optional[dict]:
    """将 arxiv paper 写入知识库"""
    arxiv_id = paper.entry_id.split("/")[-1]
    url = f"https://arxiv.org/abs/{arxiv_id}"
    abstract = paper.summary.replace("\n", " ")
    content_hash = hashlib.sha256(abstract.encode()).hexdigest()

    if deduplicator.is_duplicate(content_hash):
        return None

    meta = {
        "id": content_hash[:16],
        "type": "paper",
        "domain": domain,
        "title": paper.title,
        "title_zh": score_result.get("title_zh", ""),
        "authors": ", ".join(a.name for a in paper.authors[:5]),
        "arxiv_id": arxiv_id,
        "url": url,
        "published": paper.published.strftime("%Y-%m-%d") if paper.published else "",
        "abstract": score_result.get("contribution", "") or abstract[:200],
        "contribution": score_result.get("contribution", ""),
        "tags": score_result.get("tags", []),
        "quality_score": score_result["score"],
        "analysis_a": score_result.get("analysis_a", {}),
        "analysis_b": score_result.get("analysis_b"),
    }

    path = wiki_writer.write_paper(meta, abstract, source)
    deduplicator.record(
        fragment_id=meta["id"],
        content_hash=content_hash,
        ftype="paper",
        domain=domain,
        title=paper.title,
        url=url,
        source=source,
        created_at=datetime.now().isoformat(),
    )
    return {"title": paper.title, "score": score_result["score"], "path": str(path)}


def track_personal(days: int = 1, stage: str = "ingest") -> dict:
    """个人方向精准追踪。stage="review" 写入 review queue 而非直接入库。"""
    results = {"mode": "personal", "domains": {}, "total_new": 0, "total_filtered": 0}
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    for domain, cfg in RESEARCH_DOMAINS.items():
        query = " OR ".join(f'"{kw}"' for kw in cfg["keywords"][:8])
        client = arxiv_lib.Client()
        search = arxiv_lib.Search(
            query=query,
            max_results=50,
            sort_by=arxiv_lib.SortCriterion.SubmittedDate,
        )

        domain_results = {"new": [], "filtered": []}
        try:
            for paper in client.results(search):
                if paper.published and paper.published < cutoff:
                    continue
                arxiv_id = paper.entry_id.split("/")[-1]
                if _already_ingested(arxiv_id):
                    continue

                score_result = scorer.score_paper(paper.title, paper.summary, domain)
                if stage == "review":
                    r = _queue_paper(paper, domain, "arxiv", score_result)
                    domain_results["new"].append(r)
                elif score_result["qualified"]:
                    ingested = _ingest_paper(paper, domain, "arxiv", score_result)
                    if ingested:
                        domain_results["new"].append(ingested)
                else:
                    domain_results["filtered"].append(
                        {"title": paper.title, "score": score_result["score"],
                         "reason": score_result["reason"]}
                    )
        except Exception as e:
            domain_results["error"] = str(e)

        results["domains"][domain] = domain_results
        results["total_new"] += len(domain_results["new"])
        results["total_filtered"] += len(domain_results.get("filtered", []))

    _write_filtered_log(results)
    return results


def track_trending(days: int = 1, stage: str = "ingest") -> dict:
    """热点发现：宽泛追踪 cs.AI/LG/CL。stage="review" 写入 review queue。"""
    cfg = TRENDING_CONFIG
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    cat_query = " OR ".join(f"cat:{c}" for c in cfg["arxiv_categories"])

    client = arxiv_lib.Client()
    search = arxiv_lib.Search(
        query=cat_query,
        max_results=cfg["max_results"],
        sort_by=arxiv_lib.SortCriterion.SubmittedDate,
    )

    results = {"mode": "trending", "new": [], "filtered": 0, "total": 0}
    try:
        for paper in client.results(search):
            if paper.published and paper.published < cutoff:
                continue
            results["total"] += 1
            arxiv_id = paper.entry_id.split("/")[-1]
            if _already_ingested(arxiv_id):
                continue

            # 判断最相关的域
            best_domain, best_score_result = _find_best_domain(paper)
            if best_score_result:
                if stage == "review":
                    r = _queue_paper(paper, best_domain, "arxiv_trending", best_score_result)
                    r["domain"] = best_domain
                    results["new"].append(r)
                elif best_score_result["qualified"]:
                    ingested = _ingest_paper(paper, best_domain, "arxiv_trending", best_score_result)
                    if ingested:
                        ingested["domain"] = best_domain
                        results["new"].append(ingested)
                else:
                    results["filtered"] += 1
            else:
                results["filtered"] += 1
    except Exception as e:
        results["error"] = str(e)

    return results


def _find_best_domain(paper) -> tuple:
    """找到论文最匹配的研究域"""
    best_domain = None
    best_result = None
    best_score = TRENDING_CONFIG["min_score"]

    for domain in RESEARCH_DOMAINS:
        result = scorer.score_paper(paper.title, paper.summary, domain)
        if result["score"] > best_score:
            best_score = result["score"]
            best_domain = domain
            best_result = result

    return best_domain, best_result


def _write_filtered_log(results: dict):
    """将被过滤的论文记录到 tmp/filtered_log.md"""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    log_path = TMP_DIR / "filtered_log.md"
    today = datetime.now().strftime("%Y-%m-%d")
    lines = [f"\n## [{today}] arxiv personal track\n"]
    for domain, data in results.get("domains", {}).items():
        for p in data.get("filtered", []):
            lines.append(f"- [{p['score']:.1f}] {p['title']} — {p.get('reason', '')}\n")
    with open(log_path, "a", encoding="utf-8") as f:
        f.writelines(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["personal", "trending", "both"], default="personal")
    parser.add_argument("--days", type=int, default=1)
    parser.add_argument("--stage", choices=["ingest", "review"], default="ingest",
                        help="ingest=直接入库, review=写入审查队列")
    args = parser.parse_args()

    if args.mode in ("personal", "both"):
        r = track_personal(args.days, stage=args.stage)
        print(json.dumps(r, ensure_ascii=False, indent=2))
    if args.mode in ("trending", "both"):
        r = track_trending(args.days, stage=args.stage)
        print(json.dumps(r, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
