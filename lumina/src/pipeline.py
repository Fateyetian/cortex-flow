from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from loguru import logger

from src.models import Fragment, FragmentType
from src.processors import classifier, deduplicator, fetcher, vault_writer


def is_url(text: str) -> bool:
    try:
        result = urlparse(text.strip())
        return result.scheme in ("http", "https")
    except Exception:
        return False


def ingest(content: str, url: Optional[str] = None, source_file: Optional[str] = None) -> Optional[Fragment]:
    """
    统一摄入入口：对内容去重、分类、（必要时）抓取全文，写入 vault。
    返回 Fragment，若重复则返回 None。
    """
    raw = content.strip()

    # 如果 content 本身是一个 URL，先抓取全文
    if not url and is_url(raw):
        url = raw
        fetched = fetcher.fetch(url)
        raw = fetched if fetched else raw

    content_hash = hashlib.sha256(raw.encode()).hexdigest()

    if deduplicator.is_duplicate(content_hash):
        logger.info(f"跳过重复内容: {content_hash[:8]}...")
        return None

    # 分类打标
    try:
        meta = classifier.classify(raw, url=url)
    except Exception as e:
        logger.warning(f"分类失败，使用默认值: {e}")
        meta = {
            "type": FragmentType.text,
            "domain": None,
            "tags": [],
            "language": "zh",
            "quality_score": 5.0,
            "title": raw[:30],
        }

    fragment = Fragment(
        id=Fragment.make_id(content_hash),
        type=meta["type"],
        domain=meta["domain"],
        title=meta["title"],
        content=raw,
        url=url,
        source_file=source_file,
        tags=meta["tags"],
        language=meta["language"],
        quality_score=meta["quality_score"],
        created_at=datetime.now(),
    )

    # 落盘
    deduplicator.record(
        fragment_id=fragment.id,
        content_hash=content_hash,
        ftype=fragment.type.value,
        domain=fragment.domain,
        title=fragment.title,
        url=fragment.url,
        created_at=fragment.created_at.isoformat(),
    )
    out_path = vault_writer.write(fragment)
    logger.info(f"[Lumina] 已入库: {fragment.title[:40]} → {out_path.name}")
    return fragment
