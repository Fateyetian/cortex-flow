"""
每日论文摘要生成
扫描过去 N 小时写入的新论文，按域分组，生成结构化摘要文本
"""
import argparse
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from config import KNOWLEDGE_BASE, RESEARCH_DOMAINS


def _parse_frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    result = {}
    for line in m.group(1).splitlines():
        if ": " in line:
            k, v = line.split(": ", 1)
            result[k.strip()] = v.strip().strip('"')
    return result


def collect_recent_papers(hours: int = 24) -> dict:
    """收集最近 N 小时写入的论文，按域分组"""
    cutoff = datetime.now() - timedelta(hours=hours)
    by_domain = {d: [] for d in RESEARCH_DOMAINS}

    for domain in RESEARCH_DOMAINS:
        papers_dir = KNOWLEDGE_BASE / domain / "raw" / "papers"
        if not papers_dir.exists():
            # 兼容旧路径
            papers_dir = KNOWLEDGE_BASE / domain / "papers"
        if not papers_dir.exists():
            continue
        for f in sorted(papers_dir.glob("**/*.md"), key=lambda x: x.stat().st_mtime, reverse=True):
            if datetime.fromtimestamp(f.stat().st_mtime) < cutoff:
                continue
            text = f.read_text(encoding="utf-8")
            fm = _parse_frontmatter(text)
            if not fm.get("title"):
                continue
            # 提取 contribution（核心贡献）
            contrib_match = re.search(r"## 核心贡献\n+(.+?)(?:\n\n|\n##|$)", text, re.S)
            contribution = contrib_match.group(1).strip()[:100] if contrib_match else fm.get("abstract", "")[:100]
            by_domain[domain].append({
                "title": fm.get("title", f.stem),
                "score": float(fm.get("quality_score", 5.0)),
                "source": fm.get("source", ""),
                "contribution": contribution,
                "url": fm.get("url", ""),
            })

    return by_domain


def format_digest(by_domain: dict, date_str: str = "") -> str:
    date_str = date_str or datetime.now().strftime("%Y-%m-%d")
    domain_names = {
        "agentic_rl": "Agentic RL 算法",
        "world_model": "世界模型（AGI）",
        "strategy_game": "策略游戏 Benchmark",
    }
    source_labels = {
        "arxiv": "arxiv", "arxiv_trending": "arxiv热点",
        "huggingface": "HuggingFace", "manual": "手动投递",
        "wechat": "微信",
    }

    lines = [f"📚 今日科研摘要 [{date_str}]\n"]
    total = sum(len(v) for v in by_domain.values())

    if total == 0:
        lines.append("今日暂无新论文入库。")
        return "\n".join(lines)

    for domain, papers in by_domain.items():
        if not papers:
            continue
        name = domain_names.get(domain, domain)
        lines.append(f"\n【{name}】{len(papers)} 篇")
        for p in sorted(papers, key=lambda x: x["score"], reverse=True):
            src = p["source"].split(":")[0]
            src_label = source_labels.get(src, src)
            score_bar = "⭐" * min(int(p["score"] / 2), 5)
            lines.append(f"• [{p['score']:.1f}]{score_bar} {p['title']}（{src_label}）")
            if p["contribution"]:
                lines.append(f"  → {p['contribution']}")

    lines.append(f"\n共 {total} 篇新论文 | 由贾维斯整理")
    return "\n".join(lines)


def run(hours: int = 24) -> dict:
    by_domain = collect_recent_papers(hours)
    digest_text = format_digest(by_domain)
    total = sum(len(v) for v in by_domain.values())
    return {
        "digest": digest_text,
        "total": total,
        "by_domain": {d: len(v) for d, v in by_domain.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--hours", type=int, default=24)
    args = parser.parse_args()
    r = run(args.hours)
    print(r["digest"])
    print(f"\n--- JSON ---\n{json.dumps({'total': r['total'], 'by_domain': r['by_domain']}, ensure_ascii=False)}")
