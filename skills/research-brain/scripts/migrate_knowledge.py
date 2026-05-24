"""
知识库 Zotero 风格升级迁移脚本
1. 清理 noise（score < 6.0）→ /root/cow/tmp/_filtered/
2. 重命名论文 → YYYY-MM-DD--Venue--Full-Title.md
3. 目录分层 → papers/YYYY/Venue/
4. 生成智能索引页
"""
import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from collections import defaultdict

KNOWLEDGE_BASE = Path("/root/cow/knowledge")
TMP_FILTERED = Path("/root/cow/tmp/_filtered")

SOURCE_TO_VENUE = {
    "iclr2026_oral":             "ICLR2026-Oral",
    "iclr2026_spotlight":        "ICLR2026-Spotlight",
    "papers_cool":               "PapersCool",
    "alphaxiv":                  "alphaXiv",
    "arxiv_personal":            "arXiv",
    "arxiv_trending":            "arXiv",
    "huggingface_trending":      "HuggingFace",
    "wechat":                    "WeChat",
    "manual":                    "Manual",
    "hf_trending":               "HuggingFace",
}
for prefix in ["conference:"]:
    SOURCE_TO_VENUE = {**SOURCE_TO_VENUE, **{k: k.upper().replace(":", "-") for k in [prefix]}}

def venue_label(source: str) -> str:
    """将 source 转换为人类可读的 venue 标签"""
    if source in SOURCE_TO_VENUE:
        return SOURCE_TO_VENUE[source]
    if source.startswith("conference:"):
        parts = source.split(":")
        return f"{parts[1].upper()}{parts[2]}"
    return source.replace("_", "-").title()


def parse_frontmatter(filepath: Path) -> dict:
    """解析 Markdown 文件的 YAML frontmatter"""
    text = filepath.read_text(encoding="utf-8")
    m = re.match(r'^---\s*\n(.*?)\n---', text, re.DOTALL)
    if not m:
        return {}
    meta = {}
    for line in m.group(1).split("\n"):
        kv = re.match(r'(\w+):\s*(.*?)\s*$', line)
        if kv:
            val = kv.group(2).strip().strip('"').strip("'")
            meta[kv.group(1)] = val
    return meta


def slugify(title: str, max_len: int = 80) -> str:
    """生成 URL 友好的文件名"""
    s = title.lower()
    s = re.sub(r'[^\w\s一-鿿-]', '', s)
    s = re.sub(r'[\s_]+', '-', s)
    s = re.sub(r'-+', '-', s)
    s = s.strip('-')
    return s[:max_len]


def new_filename(meta: dict) -> str:
    """生成新格式文件名：YYYY-MM-DD--Venue--Title-Slug.md"""
    published = meta.get("published", "unknown")
    if not published or published == "unknown":
        published = meta.get("ingested_at", datetime.now().strftime("%Y-%m-%d"))
    # 取日期部分
    date_match = re.match(r'(\d{4}-\d{2}-\d{2})', published)
    date = date_match.group(1) if date_match else published[:10]

    source = meta.get("source", "unknown")
    venue = venue_label(source)

    title = meta.get("title", "untitled")
    slug = slugify(title)

    return f"{date}--{venue}--{slug}.md"


def migrate():
    print("=" * 60)
    print("知识库 Zotero 风格升级迁移")
    print("=" * 60)

    stats = {"kept": 0, "filtered": 0, "moved": 0, "errors": 0}
    all_papers = []  # 用于生成索引

    # 确保临时目录
    TMP_FILTERED.mkdir(parents=True, exist_ok=True)

    # 处理每个域
    for domain in ["agentic_rl", "world_model", "strategy_game"]:
        papers_dir = KNOWLEDGE_BASE / domain / "papers"
        if not papers_dir.exists():
            continue

        print(f"\n--- {domain} ---")
        for md_file in sorted(papers_dir.glob("*.md")):
            meta = parse_frontmatter(md_file)
            if not meta:
                print(f"  SKIP (no meta): {md_file.name}")
                stats["errors"] += 1
                continue

            score = float(meta.get("quality_score", 5.0))
            title = meta.get("title", "untitled")

            # 噪音过滤
            if score < 6.0:
                dest = TMP_FILTERED / md_file.name
                shutil.move(str(md_file), str(dest))
                stats["filtered"] += 1
                print(f"  FILTER [{score}]: {title[:50]}")
                continue

            # 新命名和目录
            new_name = new_filename(meta)
            source = meta.get("source", "unknown")
            venue = venue_label(source)
            published = meta.get("published", meta.get("ingested_at", "unknown"))
            year = published[:4] if published and len(published) >= 4 else "unknown"

            new_dir = KNOWLEDGE_BASE / domain / "papers" / year / venue
            new_dir.mkdir(parents=True, exist_ok=True)
            new_path = new_dir / new_name

            if new_path.exists():
                # 避免覆盖，加 hash 后缀
                fid = meta.get("id", "")[:4]
                new_name = new_name.replace(".md", f"-{fid}.md")
                new_path = new_dir / new_name

            shutil.move(str(md_file), str(new_path))
            stats["kept"] += 1
            print(f"  KEPT  [{score}]: {title[:50]} → {year}/{venue}/{new_name[:60]}")

            all_papers.append({
                "domain": domain,
                "title": title,
                "venue": venue,
                "year": year,
                "published": published,
                "score": score,
                "tags": _parse_tags(meta.get("tags", "")),
                "source": source,
                "path": str(new_path.relative_to(KNOWLEDGE_BASE)),
                "contribution": meta.get("contribution", ""),
                "authors": meta.get("authors", ""),
                "status": meta.get("status", "unread"),
            })

    # 清理空目录
    for domain in ["agentic_rl", "world_model", "strategy_game"]:
        papers_dir = KNOWLEDGE_BASE / domain / "papers"
        if papers_dir.exists():
            # 删除旧的扁平目录（如果为空）
            for old_file in papers_dir.glob("*.md"):
                old_file.unlink()
            # 清理空子目录
            for subdir in list(papers_dir.glob("*")):
                if subdir.is_dir() and not list(subdir.iterdir()):
                    subdir.rmdir()

    # 清理空的 concepts/ 目录
    for domain in ["agentic_rl", "world_model", "strategy_game"]:
        for sub in ["concepts"]:
            d = KNOWLEDGE_BASE / domain / sub
            if d.exists() and not list(d.iterdir()):
                d.rmdir()

    # 生成智能索引
    print("\n--- 生成智能索引 ---")
    generate_indexes(all_papers)

    # 总结
    print("\n" + "=" * 60)
    print(f"迁移完成: 保留 {stats['kept']} 篇, 过滤 {stats['filtered']} 篇, 错误 {stats['errors']}")
    print(f"过滤论文保存在: {TMP_FILTERED}")
    return stats


def _parse_tags(tags_str: str) -> list:
    """解析 tags 字段（可能是 JSON 字符串 或 YAML list）"""
    if not tags_str:
        return []
    try:
        tags = json.loads(tags_str)
        return tags if isinstance(tags, list) else [tags]
    except Exception:
        return [t.strip() for t in tags_str.replace("[", "").replace("]", "")
                .replace("'", "").split(",") if t.strip()]


def generate_indexes(all_papers: list):
    """生成智能索引页"""
    # 按域分组
    by_domain = defaultdict(list)
    for p in all_papers:
        by_domain[p["domain"]].append(p)

    for domain, papers in by_domain.items():
        papers.sort(key=lambda x: x["published"], reverse=True)

        # 1. _index.md — 时间倒序全列表
        _write_index(domain, papers)

        # 2. _top.md — score >= 8.0 精选
        top = [p for p in papers if p["score"] >= 8.0]
        _write_top(domain, top)

        # 3. _tags.md — 标签索引
        _write_tags(domain, papers)

        # 4. _venues.md — 按来源分组
        _write_venues(domain, papers)

    # 更新全局 index.md
    _write_global_index(by_domain)

    print(f"  索引页已生成: {sum(len(v) for v in by_domain.values())} 篇论文")


def _write_index(domain, papers):
    path = KNOWLEDGE_BASE / domain / "_index.md"
    lines = [
        f"# {_domain_name(domain)} — 论文索引",
        f"共 {len(papers)} 篇，按时间倒序",
        "",
        "| # | 日期 | 来源 | 评分 | 标题 |",
        "|---|------|------|------|------|",
    ]
    for i, p in enumerate(papers, 1):
        date = p["published"][:10]
        rel = p["path"].replace(f"{domain}/papers/", "")
        lines.append(f"| {i} | {date} | {p['venue']} | {p['score']:.1f} | [{p['title']}]({rel}) |")
    lines += ["", f"> 更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}"]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_top(domain, papers):
    if not papers:
        return
    path = KNOWLEDGE_BASE / domain / "_top.md"
    lines = [f"# {_domain_name(domain)} — 精选论文 (≥8.0)", "", f"共 {len(papers)} 篇", ""]
    for i, p in enumerate(papers, 1):
        rel = p["path"].replace(f"{domain}/papers/", "")
        lines.append(f"## {i}. [{p['title']}]({rel})")
        lines.append(f"**{p['venue']}** | ⭐ {p['score']:.1f} | {p['published'][:10]}")
        if p.get("contribution"):
            lines.append(f"> {p['contribution']}")
        if p.get("authors"):
            lines.append(f"> {p['authors']}")
        lines += [""]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_tags(domain, papers):
    tag_map = defaultdict(list)
    for p in papers:
        for tag in p.get("tags", []):
            if tag and tag not in ("agentic_rl", "world_model", "strategy_game"):
                tag_map[tag].append(p)

    if not tag_map:
        return

    path = KNOWLEDGE_BASE / domain / "_tags.md"
    lines = [f"# {_domain_name(domain)} — 标签索引", ""]
    for tag in sorted(tag_map.keys(), key=lambda t: -len(tag_map[t])):
        ps = tag_map[tag]
        lines.append(f"## {tag} ({len(ps)})")
        for p in ps[:10]:
            rel = p["path"].replace(f"{domain}/papers/", "")
            lines.append(f"- [{p['title']}]({rel}) [{p['score']:.1f}]")
        lines += [""]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_venues(domain, papers):
    venue_map = defaultdict(list)
    for p in papers:
        venue_map[p["venue"]].append(p)

    path = KNOWLEDGE_BASE / domain / "_venues.md"
    lines = [f"# {_domain_name(domain)} — 按来源分组", ""]
    for venue in sorted(venue_map.keys(), key=lambda v: -len(venue_map[v])):
        ps = venue_map[venue]
        lines.append(f"## {venue} ({len(ps)})")
        for p in sorted(ps, key=lambda x: x["published"], reverse=True):
            rel = p["path"].replace(f"{domain}/papers/", "")
            lines.append(f"- [{p['published'][:10]}] [{p['title']}]({rel}) [{p['score']:.1f}]")
        lines += [""]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_global_index(by_domain):
    path = KNOWLEDGE_BASE / "index.md"
    lines = [
        "# Research Brain — 知识库总索引",
        f"更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "## 快速入口",
    ]
    for domain, papers in by_domain.items():
        top_count = sum(1 for p in papers if p["score"] >= 8.0)
        lines.append(f"- [{_domain_name(domain)}]({domain}/_index.md) — {len(papers)} 篇（精选 {top_count} 篇）")
    lines += [
        "",
        "## 智能集合",
    ]
    for domain, papers in by_domain.items():
        lines.append(f"- [{_domain_name(domain)} 精选]({domain}/_top.md)")
        lines.append(f"- [{_domain_name(domain)} 标签]({domain}/_tags.md)")
        lines.append(f"- [{_domain_name(domain)} 来源]({domain}/_venues.md)")
    lines += ["", "> 所有目录页由系统自动生成，每次论文入库时更新"]
    path.write_text("\n".join(lines), encoding="utf-8")


def _domain_name(domain: str) -> str:
    return {
        "agentic_rl": "Agentic RL",
        "world_model": "世界模型",
        "strategy_game": "策略游戏",
    }.get(domain, domain)


if __name__ == "__main__":
    migrate()