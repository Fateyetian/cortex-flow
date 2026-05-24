"""
写入 /root/cow/knowledge/<domain>/papers/<YYYY>/<Venue>/<YYYY-MM-DD--Venue--Title>.md
支持方案A（快速卡片）和方案B（深度分析，score>=8）
Zotero 风格：按年份/来源分层目录，标准化命名
"""
import re
from datetime import datetime
from pathlib import Path
from config import KNOWLEDGE_BASE

SOURCE_TO_VENUE = {
    "iclr2026_oral":             "ICLR2026-Oral",
    "iclr2026_spotlight":        "ICLR2026-Spotlight",
    "papers_cool":               "PapersCool",
    "alphaxiv":                  "alphaXiv",
    "arxiv_personal":            "arXiv",
    "arxiv_trending":            "arXiv",
    "huggingface_trending":      "HuggingFace",
    "huggingface":               "HuggingFace",
    "wechat":                    "WeChat",
    "manual":                    "Manual",
    "hf_trending":               "HuggingFace",
}


def venue_label(source: str) -> str:
    if source in SOURCE_TO_VENUE:
        return SOURCE_TO_VENUE[source]
    if source.startswith("conference:"):
        parts = source.split(":")
        if len(parts) >= 3:
            return f"{parts[1].upper()}-{parts[2]}"
        return source.replace(":", "-").upper()
    return source.replace("_", "-").title()


def slugify(title: str, max_len: int = 80) -> str:
    s = title.lower()
    s = re.sub(r"[^\w\s一-鿿-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"-+", "-", s)
    s = s.strip("-")
    return s[:max_len]


def new_filename(meta: dict, source: str) -> str:
    """生成新格式文件名：YYYY-MM-DD--Venue--Title-Slug.md"""
    published = meta.get("published", "")
    today = datetime.now().strftime("%Y-%m-%d")

    date_match = re.match(r"(\d{4}-\d{2}-\d{2})", published)
    if date_match:
        date = date_match.group(1)
    elif published and len(published) == 4:
        date = meta.get("ingested_at", today)
    else:
        date = today

    venue = venue_label(source)
    title = meta.get("title", "untitled")
    slug = slugify(title)
    return f"{date}--{venue}--{slug}.md"


def write_paper(meta: dict, content: str, source: str) -> Path:
    """
    meta: scorer.score_paper() 结果合并 {id, url, title, authors, arxiv_id, published, domain}
    content: 原始摘要全文
    source: 来源标识 (arxiv_personal, alphaxiv, papers_cool, wechat, manual, ...)
    """
    domain = meta.get("domain") or "agentic_rl"
    published = meta.get("published", "")
    today = datetime.now().strftime("%Y-%m-%d")

    # 提取年份
    year = published[:4] if published and len(published) >= 4 else today[:4]
    venue = venue_label(source)

    out_dir = KNOWLEDGE_BASE / domain / "papers" / year / venue
    out_dir.mkdir(parents=True, exist_ok=True)

    fname = new_filename(meta, source)
    out_path = out_dir / fname

    if out_path.exists():
        fid = meta.get("id", "")[:4]
        fname = fname.replace(".md", f"-{fid}.md")
        out_path = out_dir / fname

    url = meta.get("url", "")
    arxiv_id = meta.get("arxiv_id", "")
    tags_yaml = str(meta.get("tags", []))
    title_escaped = meta.get("title", "").replace('"', '\\"')

    meta["ingested_at"] = meta.get("ingested_at", today)

    frontmatter = f"""---
id: "{meta.get('id', '')}"
title: "{title_escaped}"
authors: "{meta.get('authors', '')}"
arxiv_id: "{arxiv_id}"
url: "{url}"
published: "{meta.get('published', '')}"
domain: "{domain}"
source: "{source}"
tags: {tags_yaml}
quality_score: {meta.get('quality_score', 5.0)}
ingested_at: "{meta['ingested_at']}"
---"""

    body = _build_body(meta, content, url)
    out_path.write_text(frontmatter + "\n" + body, encoding="utf-8")
    _update_index(domain, meta.get("title", ""), out_path,
                  meta.get("contribution", "")[:60])
    _append_log(meta.get("title", ""), today)
    return out_path


def _build_body(meta: dict, content: str, url: str) -> str:
    title = meta.get("title", "")
    contribution = meta.get("contribution", "")
    a = meta.get("analysis_a") or {}
    b = meta.get("analysis_b")
    source_line = url or "手动投递"

    card_a = f"""
# {title}

> **来源**: {source_line}
> **核心贡献**: {contribution}

## 问题

{a.get('problem', content[:300])}

## 方法

{a.get('method', '')}

## 结果

{a.get('result', '')}

## 与研究方向的关系

{a.get('relevance', '')}
"""

    if not b:
        return card_a + "\n## 关联知识\n\n*(待补充)*\n"

    related = b.get("related_concepts", [])
    related_str = "、".join(related) if related else "*(待补充)*"

    card_b = f"""
---

## 深度分析

### 方法详解

{b.get('method_detail', '')}

### 关键实验

{b.get('key_experiments', '')}

### 局限性

{b.get('limitations', '')}

### 研究启发

{b.get('insight', '')}

## 关联知识

{related_str}
"""
    return card_a + card_b


def _update_index(domain: str, title: str, path: Path, summary: str):
    index_path = KNOWLEDGE_BASE / "index.md"
    if not index_path.exists():
        return
    rel = str(path.relative_to(KNOWLEDGE_BASE))
    line = f"- [{title}]({rel}) — {summary}"
    domain_headers = {
        "agentic_rl":    "## Agentic RL 算法",
        "world_model":   "## 世界模型（AGI 架构）",
        "strategy_game": "## 策略游戏 Benchmark",
    }
    header = domain_headers.get(domain)
    if not header:
        return
    text = index_path.read_text(encoding="utf-8")
    if rel in text:
        return
    if header in text:
        text = text.replace(header, header + "\n" + line)
    else:
        text += f"\n{header}\n{line}\n"
    index_path.write_text(text, encoding="utf-8")


def _append_log(title: str, today: str):
    log_path = KNOWLEDGE_BASE / "log.md"
    entry = f"## [{today}] ingest | {title}\n"
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(entry)