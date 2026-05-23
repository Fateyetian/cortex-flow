from __future__ import annotations

from typing import Optional

import trafilatura


def fetch(url: str) -> Optional[str]:
    """抓取网页正文，返回纯文本。失败返回 None。"""
    try:
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            return None
        text = trafilatura.extract(downloaded, include_comments=False, include_tables=True)
        return text
    except Exception:
        return None
