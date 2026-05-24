"""
全文抓取：优先 trafilatura，fallback 到 requests+正则
"""
from typing import Optional


def fetch(url: str) -> Optional[str]:
    try:
        import trafilatura
        downloaded = trafilatura.fetch_url(url)
        if downloaded:
            text = trafilatura.extract(downloaded, include_comments=False, include_tables=True)
            if text:
                return text
    except ImportError:
        pass
    except Exception:
        pass

    # fallback: requests
    try:
        import re
        import requests
        resp = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        resp.encoding = resp.apparent_encoding
        text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", resp.text, flags=re.S)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:8000] if text else None
    except Exception:
        return None
