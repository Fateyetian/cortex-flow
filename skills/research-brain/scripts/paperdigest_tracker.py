"""
PaperDigest 通用会议论文提取器
规律：https://www.paperdigest.org/{year}/{month}/{conf}-{year}-papers-highlights/
支持：ICML, ICLR, NeurIPS, AAAI, ACL, EMNLP, CVPR, ICCV, ECCV
用法：python paperdigest_tracker.py --conf icml --year 2026 --stage review
"""
import argparse
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
import review_queue as rq

# 会议→发布日期映射（PaperDigest 通常在会议结束后 2-6 周发布）
CONF_MONTHS = {
    "aaai":   ("01", "02"),
    "iclr":   ("04", "05"),
    "icml":   ("05", "06", "07"),
    "acl":    ("06", "07"),
    "cvpr":   ("06", "07"),
    "emnlp":  ("10", "11", "12"),
    "neurips":("11", "12", "01"),
    "iccv":   ("10", "11"),
}

# Agentic RL 相关关键词
RL_KEYWORDS = [
    "reinforcement learning", "policy optim", "reward", "multi-armed bandit",
    "decision", "planning", "sequential", "exploration", "credit assignment",
    "reasoning", "tool", "chain-of-thought", "self-play", "world model",
    "multi-agent", "game", "self-improv", "self-correct", "alignment",
    "preference", "human feedback", "RLHF", "LLM", "language model",
    "transformer", "in-context", "in context", "prompt", "fine-tun",
    "adaptation", "transfer", "meta-learn", "uncertainty", "robust",
    "safe", "risk", "verif", "process reward", "outcome reward",
    "GRPO", "PPO", "DPO", "policy gradient", "imitation", "inverse RL",
    "offline RL", "bandit", "MDP", "Markov", "Q-learn",
    "actor-critic", "value function", "agent", "generat", "diffusion",
    "contrastive", "representation learn",
]

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ResearchBot/1.0)"}


def find_url(conf: str, year: int) -> str:
    """尝试多个月份，找到正确的 highlights URL"""
    conf_lower = conf.lower()
    months = CONF_MONTHS.get(conf_lower, ("01", "02", "03", "04", "05", "06",
                                          "07", "08", "09", "10", "11", "12"))
    for month in months:
        url = f"https://www.paperdigest.org/{year}/{month}/{conf_lower}-{year}-papers-highlights/"
        try:
            resp = requests.head(url, headers=HEADERS, timeout=10)
            if resp.status_code == 200:
                return url
        except Exception:
            pass
        time.sleep(0.3)
    return ""


def extract_papers(html: str) -> list[dict]:
    """从 PaperDigest highlights 页面提取论文列表"""
    papers = []
    rows = re.findall(
        r'<tr>\s*<td>(\d+)</td>\s*<td><a\s+href=["\']?(https://www\.paperdigest\.org/(?:paper|reader)/\?paper_id=([^>\"\'\s]+))[^>]*><b>(.*?)</b></a>',
        html, re.S
    )
    for num, url, pid, title in rows:
        title = re.sub(r'<[^>]+>', '', title).strip()
        papers.append({"num": int(num), "title": title, "paper_id": pid.strip(), "url": url.strip()})

    # 备用模式：通用 paper_id 提取（匹配多种格式如 icml-12345-2026, nips-forum-id-xxx-2025, emnlp-2025.emnlp-main.1025）
    if not papers:
        titles_with_ids = re.findall(
            r'paper_id=([^">\s]+)[^>]*><b>(.*?)</b>',
            html
        )
        for pid, title in titles_with_ids:
            title = re.sub(r'<[^>]+>', '', title).strip()
            papers.append({
                "num": 0, "title": title,
                "paper_id": pid,
                "url": f"https://www.paperdigest.org/reader/?paper_id={pid}",
            })
    return papers


def is_rl_related(title: str) -> bool:
    """检查论文是否与 RL/Agent/LLM 相关"""
    tl = title.lower()
    return any(kw.lower() in tl for kw in RL_KEYWORDS)


def run(conf: str, year: int, stage: str = "ingest") -> dict:
    conf_upper = conf.upper()
    url = find_url(conf, year)
    if not url:
        return {"error": f"No highlights page found for {conf_upper} {year}"}

    print(f"Fetching: {url}")
    try:
        resp = requests.get(url, headers=HEADERS, timeout=60)
        resp.raise_for_status()
    except Exception as e:
        return {"error": f"Failed to fetch {url}: {e}"}

    papers = extract_papers(resp.text)
    if not papers:
        return {"error": f"No papers extracted from {url}", "url": url}

    print(f"Extracted {len(papers)} papers")

    seen = set()
    for i in rq.list_queue("pending"):
        seen.add(i.get("title", "").lower().strip()[:80])

    result = {"source": f"paperdigest:{conf}_{year}", "url": url,
              "total": len(papers), "relevant": 0, "filtered": 0, "added": 0}

    for p in papers:
        if not is_rl_related(p["title"]):
            result["filtered"] += 1
            continue
        result["relevant"] += 1

        if p["title"].lower()[:80] in seen:
            continue
        seen.add(p["title"].lower()[:80])

        item = {
            "title": p["title"],
            "abstract": f"{conf_upper} {year} paper #{p['num']}. PaperDigest ID: {p['paper_id']}",
            "score": 5.5,
            "domain": "agentic_rl",
            "source": f"paperdigest:{conf}_{year}",
            "url": p["url"],
            "arxiv_id": "",
            "authors": "",
            "published": str(year),
            "tags": [f"{conf_upper}{year}", "paperdigest"],
            "reason": f"{conf_upper} {year} #{p['num']} from PaperDigest",
        }

        if stage == "review":
            rq.add(item)
            result["added"] += 1
        else:
            # Direct ingest path (future)
            pass

    print(f"Relevant: {result['relevant']}, Added: {result['added']}, Filtered: {result['filtered']}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--conf", required=True, help="icml|iclr|neurips|aaai|acl|emnlp|cvpr")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--stage", choices=["ingest", "review"], default="review")
    args = parser.parse_args()

    r = run(args.conf, args.year, stage=args.stage)
    import json
    print(json.dumps(r, ensure_ascii=False, indent=2))
