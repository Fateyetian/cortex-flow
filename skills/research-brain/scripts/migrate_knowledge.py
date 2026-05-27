"""
知识库 v2 迁移脚本：papers/ → raw/papers/ + 多内容类型目录
1. 创建 raw/{papers,articles,assets,notes,transcripts}/ 每域
2. 移动 papers/YYYY/Venue/ → raw/papers/YYYY/Venue/
3. 更新智能索引页路径引用
4. 创建向后兼容 symlink: papers → raw/papers
5. 支持 --dry-run 预览
"""
import argparse
import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from collections import defaultdict

KNOWLEDGE_BASE = Path("/root/cow/knowledge")
RAW_SUBDIRS = ["papers", "articles", "assets", "notes", "transcripts"]
DOMAINS = ["agentic_rl", "world_model", "strategy_game"]


def migrate(dry_run: bool = False):
    print("=" * 60)
    print(f"知识库 v2 迁移：papers/ → raw/papers/ {'[DRY RUN]' if dry_run else ''}")
    print("=" * 60)

    stats = {"raw_dirs_created": 0, "papers_moved": 0, "indexes_updated": 0, "symlinks": 0}

    # Step 1: 创建 raw/ 子目录
    print("\n--- Step 1: 创建 raw/ 子目录 ---")
    for domain in DOMAINS:
        for sub in RAW_SUBDIRS:
            d = KNOWLEDGE_BASE / domain / "raw" / sub
            if not d.exists():
                if not dry_run:
                    d.mkdir(parents=True, exist_ok=True)
                print(f"  CREATE {d.relative_to(KNOWLEDGE_BASE)}")
                stats["raw_dirs_created"] += 1

    # Step 2: 移动 papers/ → raw/papers/
    print("\n--- Step 2: 移动 papers/ → raw/papers/ ---")
    for domain in DOMAINS:
        old_papers = KNOWLEDGE_BASE / domain / "papers"
        new_papers = KNOWLEDGE_BASE / domain / "raw" / "papers"

        if not old_papers.exists() or not old_papers.is_dir():
            continue
        # 如果是 symlink，跳过
        if old_papers.is_symlink():
            print(f"  SKIP {domain}/papers (已是 symlink)")
            continue

        for item in sorted(old_papers.iterdir()):
            dest = new_papers / item.name
            if dest.exists():
                print(f"  SKIP {item.name} (目标已存在)")
                continue
            if not dry_run:
                shutil.move(str(item), str(dest))
            print(f"  MOVE  {domain}/papers/{item.name} → raw/papers/{item.name}")
            stats["papers_moved"] += 1

        # 清理空 papers/ 目录，创建 symlink
        if not dry_run:
            try:
                remaining = list(old_papers.iterdir())
                if not remaining:
                    old_papers.rmdir()
                    os.symlink(str(new_papers.relative_to(old_papers.parent)), str(old_papers))
                    print(f"  LINK  {domain}/papers → raw/papers/")
                    stats["symlinks"] += 1
            except OSError:
                pass

    # Step 3: 更新索引页路径引用
    print("\n--- Step 3: 更新索引页路径 ---")
    all_papers = _scan_all_papers()
    if not dry_run:
        generate_indexes(all_papers)
        stats["indexes_updated"] += len(DOMAINS) * 4 + 1  # 4 per-domain + 1 global
    else:
        print(f"  (dry-run) 将更新 {len(all_papers)} 篇论文的索引路径")

    # 总结
    print("\n" + "=" * 60)
    print(f"迁移{'预览' if dry_run else ''}完成:")
    print(f"  新建 raw/ 子目录: {stats['raw_dirs_created']}")
    print(f"  移动论文目录:     {stats['papers_moved']}")
    print(f"  更新索引页:       {stats['indexes_updated']}")
    print(f"  创建 symlink:    {stats['symlinks']}")
    return stats


def _scan_all_papers() -> list[dict]:
    """从 raw/papers/ 扫描所有论文元数据"""
    all_papers = []
    for domain in DOMAINS:
        papers_dir = KNOWLEDGE_BASE / domain / "raw" / "papers"
        if not papers_dir.exists():
            continue
        for md_file in sorted(papers_dir.glob("**/*.md")):
            meta = _parse_frontmatter(md_file)
            if not meta:
                continue
            published = meta.get("published", meta.get("ingested_at", "unknown"))
            all_papers.append({
                "domain": domain,
                "title": meta.get("title", "untitled"),
                "venue": _venue_label(meta.get("source", "unknown")),
                "year": published[:4] if published and len(published) >= 4 else "unknown",
                "published": published,
                "score": float(meta.get("quality_score", 5.0)),
                "tags": _parse_tags(meta.get("tags", "")),
                "source": meta.get("source", "unknown"),
                "path": str(md_file.relative_to(KNOWLEDGE_BASE)),
                "contribution": meta.get("contribution", ""),
                "authors": meta.get("authors", ""),
            })
    return all_papers


SOURCE_TO_VENUE = {
    "iclr2026_oral": "ICLR2026-Oral", "iclr2026_spotlight": "ICLR2026-Spotlight",
    "papers_cool": "PapersCool", "alphaxiv": "alphaXiv",
    "arxiv_personal": "arXiv", "arxiv_trending": "arXiv",
    "huggingface_trending": "HuggingFace", "huggingface": "HuggingFace",
    "wechat": "WeChat", "manual": "Manual", "hf_trending": "HuggingFace",
}


def _venue_label(source: str) -> str:
    if source in SOURCE_TO_VENUE:
        return SOURCE_TO_VENUE[source]
    if source.startswith("conference:"):
        parts = source.split(":")
        if len(parts) >= 3:
            return f"{parts[1].upper()}-{parts[2]}"
    return source.replace("_", "-").title()


def _parse_frontmatter(filepath: Path) -> dict:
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


def _parse_tags(tags_str: str) -> list:
    if not tags_str:
        return []
    try:
        tags = json.loads(tags_str)
        return tags if isinstance(tags, list) else [tags]
    except Exception:
        return [t.strip() for t in tags_str.replace("[", "").replace("]", "")
                .replace("'", "").split(",") if t.strip()]


def generate_indexes(all_papers: list):
    by_domain = defaultdict(list)
    for p in all_papers:
        by_domain[p["domain"]].append(p)

    for domain, papers in by_domain.items():
        papers.sort(key=lambda x: x["published"], reverse=True)
        _write_index(domain, papers)
        top = [p for p in papers if p["score"] >= 8.0]
        _write_top(domain, top)
        _write_tags(domain, papers)
        _write_venues(domain, papers)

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
        rel = p["path"].replace(f"{domain}/raw/papers/", "")
        lines.append(f"| {i} | {date} | {p['venue']} | {p['score']:.1f} | [{p['title']}]({rel}) |")
    lines += ["", f"> 更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}"]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_top(domain, papers):
    if not papers:
        return
    path = KNOWLEDGE_BASE / domain / "_top.md"
    lines = [f"# {_domain_name(domain)} — 精选论文 (≥8.0)", "", f"共 {len(papers)} 篇", ""]
    for i, p in enumerate(papers, 1):
        rel = p["path"].replace(f"{domain}/raw/papers/", "")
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
            if tag and tag not in DOMAINS:
                tag_map[tag].append(p)
    if not tag_map:
        return
    path = KNOWLEDGE_BASE / domain / "_tags.md"
    lines = [f"# {_domain_name(domain)} — 标签索引", ""]
    for tag in sorted(tag_map.keys(), key=lambda t: -len(tag_map[t])):
        ps = tag_map[tag]
        lines.append(f"## {tag} ({len(ps)})")
        for p in ps[:10]:
            rel = p["path"].replace(f"{domain}/raw/papers/", "")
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
            rel = p["path"].replace(f"{domain}/raw/papers/", "")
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
    lines += ["", "## 智能集合"]
    for domain, papers in by_domain.items():
        lines.append(f"- [{_domain_name(domain)} 精选]({domain}/_top.md)")
        lines.append(f"- [{_domain_name(domain)} 标签]({domain}/_tags.md)")
        lines.append(f"- [{_domain_name(domain)} 来源]({domain}/_venues.md)")
    lines += ["", "> 所有目录页由系统自动生成，每次论文入库时更新"]
    path.write_text("\n".join(lines), encoding="utf-8")


def _domain_name(domain: str) -> str:
    return {"agentic_rl": "Agentic RL", "world_model": "世界模型",
            "strategy_game": "策略游戏"}.get(domain, domain)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="仅预览，不实际执行")
    args = parser.parse_args()
    migrate(dry_run=args.dry_run)
