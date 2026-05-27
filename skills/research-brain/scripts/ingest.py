"""
采集管线入口
用法：python ingest.py --content "<文字或URL>" --source "wechat|manual|..."
      python ingest.py --url "https://arxiv.org/abs/..." --source "arxiv"
返回 JSON 到 stdout
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import classifier
import deduplicator
import fetcher
import wiki_writer
from config import RESEARCH_DOMAINS


def is_url(text: str) -> bool:
    try:
        r = urlparse(text.strip())
        return r.scheme in ("http", "https")
    except Exception:
        return False


def ingest(content: str, url: Optional[str] = None, source: str = "manual") -> dict:
    raw = content.strip()

    # 若 content 本身是 URL，先抓全文
    if not url and is_url(raw):
        url = raw
        fetched = fetcher.fetch(url)
        raw = fetched if fetched else raw

    content_hash = hashlib.sha256(raw.encode()).hexdigest()

    if deduplicator.is_duplicate(content_hash):
        return {"status": "duplicate", "message": "内容已存在，跳过"}

    # 分类打标
    meta = classifier.classify(raw, url=url)
    meta["id"] = content_hash[:16]
    meta["url"] = url or ""

    # 过滤非研究域内容（domain=None 归入 agentic_rl 作为默认兜底，并降低评分提示）
    if meta["domain"] is None:
        meta["domain"] = "agentic_rl"  # 兜底，保留但标记
        meta["tags"].append("待分类")

    # 写入知识库
    path = wiki_writer.write_paper(meta, raw, source)

    # 去重记录
    deduplicator.record(
        fragment_id=meta["id"],
        content_hash=content_hash,
        ftype=meta["type"],
        domain=meta["domain"],
        title=meta["title"],
        url=url,
        source=source,
        created_at=datetime.now().isoformat(),
    )

    # 简单 idea 关联检测（检查同域已有论文数量，触发提示）
    idea = _quick_idea_hint(meta)

    return {
        "status": "ok",
        "id": meta["id"],
        "title": meta["title"],
        "domain": meta["domain"],
        "domain_name": RESEARCH_DOMAINS.get(meta["domain"], {}).get("name", meta["domain"]),
        "quality_score": meta["quality_score"],
        "tags": meta["tags"],
        "path": str(path),
        "idea": idea,
        "source": source,
    }


def _quick_idea_hint(meta: dict) -> str:
    """简单扫描同域已有论文，生成关联提示（无需 LLM，基于关键词重叠）"""
    domain = meta.get("domain")
    if not domain:
        return ""
    papers_dir = Path(f"/root/cow/knowledge/{domain}/raw/papers")
    if not papers_dir.exists():
        # 兼容旧路径
        papers_dir = Path(f"/root/cow/knowledge/{domain}/papers")
    if not papers_dir.exists():
        return ""
    existing = list(papers_dir.glob("**/*.md"))
    if len(existing) < 2:
        return ""
    # 简单标签重叠检测
    new_tags = set(t.lower() for t in meta.get("tags", []))
    for p in existing[-10:]:
        text = p.read_text(encoding="utf-8")
        if any(tag in text.lower() for tag in new_tags if len(tag) > 3):
            matched_title = p.stem.split("-", 1)[-1].replace("-", " ")
            return f"与已有论文「{matched_title}」存在关键词重叠，可能有关联"
    return ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--content", default="")
    parser.add_argument("--url", default="")
    parser.add_argument("--source", default="manual")
    args = parser.parse_args()

    text = args.content or args.url
    url = args.url if args.url and is_url(args.url) else None

    if not text:
        print(json.dumps({"status": "error", "message": "缺少 content 或 url 参数"}))
        sys.exit(1)

    result = ingest(text, url=url, source=args.source)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
