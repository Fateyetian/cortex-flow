from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from src.config import settings
from src.models import Fragment


def write(fragment: Fragment) -> Path:
    """将 Fragment 写入 vault/fragments/<type>/<YYYY-MM>/<slug>.md，返回路径。"""
    month = fragment.created_at.strftime("%Y-%m")
    slug = _make_slug(fragment)
    out_dir = settings.fragments_dir / fragment.type.value / month
    out_dir.mkdir(parents=True, exist_ok=True)

    out_path = out_dir / f"{slug}.md"
    if out_path.exists():
        return out_path

    out_path.write_text(_render(fragment), encoding="utf-8")
    return out_path


def _make_slug(fragment: Fragment) -> str:
    base = fragment.title[:40] if fragment.title else fragment.id
    slug = re.sub(r"[^\w一-鿿]+", "-", base).strip("-").lower()
    slug = re.sub(r"-+", "-", slug) or fragment.id[:8]
    return f"{fragment.id[:6]}-{slug}"


def _render(f: Fragment) -> str:
    tags_str = ", ".join(f'"{t}"' for t in f.tags)
    lines = [
        "---",
        f'id: "{f.id}"',
        f'type: "{f.type.value}"',
        f'domain: "{f.domain or ""}"',
        f'title: "{f.title}"',
        f'url: "{f.url or ""}"',
        f'tags: [{tags_str}]',
        f'language: "{f.language}"',
        f'quality_score: {f.quality_score:.1f}',
        f'created_at: "{f.created_at.strftime("%Y-%m-%d %H:%M")}"',
        "---",
        "",
        f"# {f.title}",
        "",
        f.content,
        "",
        f"---",
        f"*来源：{f.url or '手动投递'}*",
    ]
    return "\n".join(lines)
