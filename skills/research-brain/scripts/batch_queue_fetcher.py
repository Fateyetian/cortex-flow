"""
快速批量抓取 arxiv 论文到 Review Queue（跳过 LLM 评分，后续审查时再评分）
用法：python batch_queue_fetcher.py --days 120 --max-per-query 30
"""
import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import arxiv as arxiv_lib

# 确保可导入同级模块
sys.path.insert(0, str(Path(__file__).parent))
import review_queue as rq


# 三域检索关键词 — Agentic RL 核心方向
SEARCH_QUERIES = {
    "agentic_rl": [
        '("reinforcement learning" AND "LLM" AND agent)',
        '("reinforcement learning" AND "language model" AND (reasoning OR planning OR tool))',
        '("GRPO" OR "group relative policy optimization")',
        '("reward model" AND "LLM" AND (reasoning OR agent))',
        '("process reward model" OR "outcome reward model") AND language',
        '("RLHF" AND agent AND (reasoning OR planning))',
        '("multi-step reasoning" AND "reinforcement learning")',
        '("tool use" AND "reinforcement learning" AND LLM)',
        '("credit assignment" AND "LLM" AND "reinforcement learning")',
        '("self-improvement" AND "LLM" AND "reinforcement learning")',
        '("agent" AND "reinforcement learning" AND "language model" AND (environment OR interaction))',
    ],
    "world_model": [
        '("world model" AND "LLM" AND agent)',
        '("world model" AND "reinforcement learning" AND language)',
    ],
    "strategy_game": [
        '("multi-agent" AND "reinforcement learning" AND LLM)',
        '("game" AND "reinforcement learning" AND "language model")',
    ],
}


def fetch_papers(query: str, max_results: int, days: int) -> list:
    """Fetch papers from arxiv API"""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    client = arxiv_lib.Client()
    search = arxiv_lib.Search(
        query=query,
        max_results=max_results,
        sort_by=arxiv_lib.SortCriterion.SubmittedDate,
    )
    papers = []
    try:
        for paper in client.results(search):
            if paper.published and paper.published < cutoff:
                continue
            papers.append(paper)
    except Exception as e:
        print(f"  Error on query '{query[:60]}...': {e}")
    return papers


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=120)
    parser.add_argument("--max-per-query", type=int, default=30)
    args = parser.parse_args()

    total_added = 0
    seen_titles = set()

    # 统计已有队列中的标题（去重）
    existing = rq.list_queue("pending")
    for item in existing:
        seen_titles.add(item.get("title", "").lower().strip())

    for domain, queries in SEARCH_QUERIES.items():
        print(f"\n## Domain: {domain}")
        for query in queries:
            print(f"  Searching: {query[:80]}...")
            papers = fetch_papers(query, args.max_per_query, args.days)
            print(f"    Found {len(papers)} papers")

            for paper in papers:
                title = paper.title.lower().strip()
                if title in seen_titles:
                    continue
                seen_titles.add(title)

                arxiv_id = paper.entry_id.split("/")[-1]
                abstract = paper.summary.replace("\n", " ")
                url = f"https://arxiv.org/abs/{arxiv_id}"

                item = {
                    "title": paper.title,
                    "abstract": abstract,
                    "score": 5.5,  # placeholder — real scoring on review
                    "domain": domain,
                    "source": f"arxiv_batch:{domain}",
                    "url": url,
                    "arxiv_id": arxiv_id,
                    "authors": ", ".join(a.name for a in paper.authors[:5]),
                    "published": paper.published.strftime("%Y-%m-%d") if paper.published else "",
                    "tags": [domain, "batch_fetched"],
                    "reason": f"批量抓取: {query[:60]}",
                }
                rq.add(item)
                total_added += 1

            if total_added % 50 == 0:
                print(f"  ... {total_added} papers queued so far")

    print(f"\n=== Done: {total_added} papers added to review queue ===")


if __name__ == "__main__":
    main()
