"""
HuggingFace Papers 热榜抓取
抓取 huggingface.co/papers，过滤高赞 + 三域相关论文写入知识库
"""
import hashlib
import json
import re
import sys
from datetime import datetime

import requests
import scorer
import wiki_writer
import deduplicator
from config import HF_CONFIG, RESEARCH_DOMAINS


def fetch_hf_papers() -> list[dict]:
    """抓取 HF Papers 页面，提取论文列表"""
    try:
        resp = requests.get(HF_CONFIG["url"], timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        html = resp.text
    except Exception as e:
        return []

    papers = []
    # 匹配论文卡片：标题 + arxiv 链接 + 点赞数
    # HF papers 页面结构：/papers/<arxiv_id>
    pattern = r'href="/papers/([\d.]+)"[^>]*>.*?<[^>]+>([^<]{10,200})</[^>]+>.*?(\d+)\s*(?:upvote|like)'
    for m in re.finditer(pattern, html, re.S):
        arxiv_id, title, upvotes = m.group(1), m.group(2).strip(), int(m.group(3))
        papers.append({"arxiv_id": arxiv_id, "title": title, "upvotes": upvotes})

    # 如果正则未匹配到（页面结构变化），尝试提取所有 /papers/ 链接
    if not papers:
        ids = re.findall(r'/papers/([\d]+\.[\d]+)', html)
        for aid in set(ids[:30]):
            papers.append({"arxiv_id": aid, "title": "", "upvotes": 0})

    return papers


def fetch_arxiv_abstract(arxiv_id: str) -> dict:
    """从 arxiv API 获取论文详情"""
    try:
        import arxiv as arxiv_lib
        client = arxiv_lib.Client()
        search = arxiv_lib.Search(id_list=[arxiv_id])
        results = list(client.results(search))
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
    papers = fetch_hf_papers()
    results = {"source": "huggingface", "new": [], "filtered": 0, "total": len(papers)}

    for p in papers:
        upvotes = p.get("upvotes", 0)
        arxiv_id = p["arxiv_id"]

        # 获取详情
        detail = fetch_arxiv_abstract(arxiv_id)
        if not detail:
            continue

        title = detail["title"]
        abstract = detail["abstract"]
        content_hash = hashlib.sha256(abstract.encode()).hexdigest()

        if deduplicator.is_duplicate(content_hash):
            continue

        # 评分：选最相关域
        best_domain, best_result = None, None
        best_score = 5.0  # HF 热榜门槛略低于 arxiv trending
        for domain in RESEARCH_DOMAINS:
            result = scorer.score_paper(title, abstract, domain)
            if result["score"] > best_score:
                best_score = result["score"]
                best_domain = domain
                best_result = result

        # 高赞论文降低门槛（upvotes > min_upvotes 时降低 1 分要求）
        effective_min = (5.0 if upvotes >= HF_CONFIG["min_upvotes"] else 6.5)
        if best_result and best_score >= effective_min:
            url = f"https://arxiv.org/abs/{arxiv_id}"
            meta = {
                "id": content_hash[:16],
                "type": "paper",
                "domain": best_domain,
                "title": title,
                "authors": detail.get("authors", ""),
                "arxiv_id": arxiv_id,
                "url": url,
                "published": detail.get("published", ""),
                "abstract": best_result.get("contribution", "") or abstract[:200],
                "contribution": best_result.get("contribution", ""),
                "tags": best_result.get("tags", []) + [f"hf_upvotes:{upvotes}"],
                "quality_score": best_score,
            }
            path = wiki_writer.write_paper(meta, abstract, f"huggingface")
            deduplicator.record(
                fragment_id=meta["id"],
                content_hash=content_hash,
                ftype="paper",
                domain=best_domain,
                title=title,
                url=url,
                source="huggingface",
                created_at=datetime.now().isoformat(),
            )
            results["new"].append({
                "title": title, "domain": best_domain,
                "score": best_score, "upvotes": upvotes,
                "path": str(path),
            })
        else:
            results["filtered"] += 1

    return results


if __name__ == "__main__":
    r = run()
    print(json.dumps(r, ensure_ascii=False, indent=2))
