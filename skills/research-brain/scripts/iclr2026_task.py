"""
ICLR 2026 Oral/Spotlight agentic RL 论文检索、评分、入库、Poster 生成推送
用法：python iclr2026_task.py
"""
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import requests
import arxiv as arxiv_lib
from openai import OpenAI

import scorer
import wiki_writer
import deduplicator
import notify
from config import KNOWLEDGE_BASE, DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ResearchBot/1.0)"}

AGENTIC_RL_KEYWORDS = [
    "reinforcement learning", "rlhf", "grpo", "ppo", "dpo", "policy gradient",
    "reward model", "llm agent", "language agent", "agentic", "agent training",
    "multi-agent", "tool use", "planning", "reasoning", "chain-of-thought",
    "self-play", "alignment", "rl from human feedback", "preference optimization",
    "actor-critic", "value function", "q-learning", "on-policy", "off-policy",
    "exploration", "reward shaping", "curriculum", "imitation learning",
]

def _keyword_match(text: str) -> float:
    """快速关键词预过滤，返回命中数"""
    text_lower = text.lower()
    return sum(1 for kw in AGENTIC_RL_KEYWORDS if kw in text_lower)


def fetch_iclr2026_oral() -> list[dict]:
    """拉取 ICLR 2026 Oral 全部论文"""
    papers = []
    offset = 0
    print("Fetching ICLR 2026 Oral from OpenReview...", flush=True)
    while True:
        r = requests.get(
            "https://api2.openreview.net/notes",
            params={"content.venue": "ICLR 2026 Oral", "limit": 100, "offset": offset},
            headers=HEADERS, timeout=20
        )
        notes = r.json().get("notes", [])
        if not notes:
            break
        papers.extend(notes)
        print(f"  fetched {len(papers)} ...", flush=True)
        if len(notes) < 100:
            break
        offset += 100
        time.sleep(0.3)
    return papers


def _extract_note(note: dict) -> dict:
    """从 OpenReview note 提取 title/abstract/arxiv_id"""
    c = note.get("content", {})
    def val(field):
        v = c.get(field, {})
        return v.get("value", v) if isinstance(v, dict) else v

    title    = val("title") or ""
    abstract = val("abstract") or ""
    arxiv_id = ""
    # 尝试从 authorids / html / pdf 中提取 arxiv id
    for field in ["_bibtex", "html", "code", "venue"]:
        v = str(val(field))
        import re
        m = re.search(r"([\d]{4}\.[\d]{4,6})", v)
        if m:
            arxiv_id = m.group(1)
            break

    # 从 authorids 找 arxiv 链接
    links = val("pdf") or ""
    import re
    m = re.search(r"([\d]{4}\.[\d]{4,6})", str(links))
    if m and not arxiv_id:
        arxiv_id = m.group(1)

    authors_list = val("authors") or []
    authors = ", ".join(authors_list[:5]) if isinstance(authors_list, list) else str(authors_list)

    return {
        "title": title,
        "abstract": abstract,
        "authors": authors,
        "arxiv_id": arxiv_id,
        "published": "2026",
        "venue": "ICLR 2026 Oral",
    }


def filter_agentic_rl(notes: list[dict], top_n: int = 40) -> list[dict]:
    """关键词预过滤，取命中数最多的 top_n"""
    scored = []
    for n in notes:
        info = _extract_note(n)
        hits = _keyword_match(info["title"] + " " + info["abstract"])
        if hits > 0:
            info["kw_hits"] = hits
            scored.append(info)
    scored.sort(key=lambda x: x["kw_hits"], reverse=True)
    print(f"  Keyword filter: {len(scored)}/{len(notes)} matched, taking top {top_n}", flush=True)
    return scored[:top_n]


def score_and_select(candidates: list[dict], target: int = 10) -> list[dict]:
    """用 DeepSeek 评分，取前 target 篇"""
    print(f"Scoring {len(candidates)} candidates with DeepSeek...", flush=True)
    results = []
    for i, p in enumerate(candidates):
        title = p["title"]
        abstract = p["abstract"]
        print(f"  [{i+1}/{len(candidates)}] {title[:60]}", flush=True)
        score_result = scorer.score_paper(title, abstract, "agentic_rl")
        p.update(score_result)
        print(f"    score={score_result['score']:.1f}  {score_result['contribution'][:50]}", flush=True)
        results.append(p)
        time.sleep(0.5)

    results.sort(key=lambda x: x["score"], reverse=True)
    selected = [r for r in results if r["score"] >= 6.0][:target]
    print(f"  Selected {len(selected)} papers (score >= 6.0)", flush=True)
    return selected


def ingest_papers(papers: list[dict]) -> list[dict]:
    """入库 wiki"""
    print("Ingesting to wiki...", flush=True)
    ingested = []
    for p in papers:
        abstract = p["abstract"]
        content_hash = hashlib.sha256(abstract.encode()).hexdigest()

        if deduplicator.is_duplicate(content_hash):
            print(f"  SKIP (dup): {p['title'][:60]}", flush=True)
            continue

        arxiv_id = p.get("arxiv_id", "")
        url = f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else ""

        meta = {
            "id":            content_hash[:16],
            "type":          "paper",
            "domain":        "agentic_rl",
            "title":         p["title"],
            "authors":       p.get("authors", ""),
            "arxiv_id":      arxiv_id,
            "url":           url,
            "published":     p.get("published", "2026"),
            "abstract":      p.get("contribution", "") or abstract[:200],
            "contribution":  p.get("contribution", ""),
            "tags":          p.get("tags", []) + ["ICLR2026", "Oral"],
            "quality_score": p["score"],
            "analysis_a":    p.get("analysis_a"),
            "analysis_b":    p.get("analysis_b"),
        }
        path = wiki_writer.write_paper(meta, abstract, "iclr2026_oral")
        deduplicator.record(
            fragment_id=meta["id"], content_hash=content_hash,
            ftype="paper", domain="agentic_rl", title=p["title"],
            url=url, source="iclr2026_oral",
            created_at=datetime.now().isoformat(),
        )
        p["wiki_path"] = str(path)
        ingested.append(p)
        print(f"  SAVED [{p['score']:.1f}]: {p['title'][:60]}", flush=True)

    return ingested


def generate_poster(paper: dict) -> str:
    """用 DeepSeek 生成微信适配的 Poster 文本"""
    client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    a = paper.get("analysis_a") or {}
    b = paper.get("analysis_b") or {}

    detail = ""
    if b:
        detail = f"""
方法详解：{b.get('method_detail','')}
关键实验：{b.get('key_experiments','')}
局限性：{b.get('limitations','')}
启发：{b.get('insight','')}"""

    prompt = f"""为以下 ICLR 2026 论文生成一份精炼的微信推送 Poster，适合在微信中阅读，格式如下：

📄 论文标题（中文翻译）
📍 会议：ICLR 2026 Oral | 评分：{paper['score']:.1f}/10

🎯 解决问题
{a.get('problem','')}

🔧 核心方法
{a.get('method','')}
{detail}

📊 关键结果
{a.get('result','')}

💡 研究启发
{a.get('relevance','')}

🔗 {paper.get('arxiv_id','') and f"arxiv: {paper.get('arxiv_id','')}"}

---
论文信息：
Title: {paper['title']}
Authors: {paper.get('authors','')[:80]}
Contribution: {paper.get('contribution','')}

要求：
- 输出纯文本，保留 emoji
- 标题给出中文翻译
- 每个模块控制在 2-4 句话
- 整体控制在 300 字以内"""

    try:
        resp = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            temperature=0.3,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"【{paper['title']}】\n评分: {paper['score']:.1f}\n{paper.get('contribution','')}"


def push_posters(top3: list[dict]):
    """生成并推送 top3 poster 到微信"""
    print("Generating posters...", flush=True)
    all_posters = []
    for i, p in enumerate(top3):
        print(f"  Poster {i+1}/3: {p['title'][:50]}", flush=True)
        poster = generate_poster(p)
        all_posters.append(poster)

    header = f"🎓 ICLR 2026 Oral | Agentic RL 精选\n共入库 {len(top3)} 篇，以下为 Top 3 Poster\n{'='*30}\n\n"
    full_msg = header + "\n\n" + ("─"*30+"\n\n").join(all_posters)
    notify.push_weixin(full_msg)
    print("  Pushed to WeChat ✓", flush=True)
    return all_posters


def run():
    # Step 1: 拉取
    notes = fetch_iclr2026_oral()
    print(f"\nTotal Oral papers: {len(notes)}\n")

    # Step 2: 关键词过滤
    candidates = filter_agentic_rl(notes, top_n=40)

    # Step 3: DeepSeek 评分，选 top 10
    selected = score_and_select(candidates, target=10)

    # Step 4: 入库
    ingested = ingest_papers(selected)

    # Step 5: 生成 Poster 并推送 top 3
    top3 = ingested[:3]
    posters = push_posters(top3)

    # 输出汇总
    print("\n" + "="*50)
    print(f"Done! Ingested {len(ingested)} papers to wiki")
    print("Top papers:")
    for p in ingested:
        print(f"  [{p['score']:.1f}] {p['title'][:70]}")

    result = {
        "total_oral": len(notes),
        "candidates": len(candidates),
        "ingested": len(ingested),
        "papers": [{"title": p["title"], "score": p["score"],
                    "contribution": p.get("contribution","")} for p in ingested],
    }
    with open("/root/cow/tmp/iclr2026_result.json", "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return result


if __name__ == "__main__":
    run()
