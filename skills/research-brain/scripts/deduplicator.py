"""
SHA256 去重模块，DB 存于 /root/cow/tmp/dedup.db
"""
import sqlite3
from config import DEDUP_DB


def _conn():
    con = sqlite3.connect(DEDUP_DB)
    con.execute("""
        CREATE TABLE IF NOT EXISTS fragments (
            id           TEXT PRIMARY KEY,
            content_hash TEXT UNIQUE,
            type         TEXT,
            domain       TEXT,
            title        TEXT,
            url          TEXT,
            source       TEXT,
            created_at   TEXT
        )
    """)
    con.commit()
    return con


def is_duplicate(content_hash: str) -> bool:
    with _conn() as con:
        row = con.execute(
            "SELECT 1 FROM fragments WHERE content_hash = ?", (content_hash,)
        ).fetchone()
    return row is not None


def record(fragment_id: str, content_hash: str, ftype: str, domain: str | None,
           title: str, url: str | None, source: str, created_at: str) -> None:
    with _conn() as con:
        con.execute(
            "INSERT OR IGNORE INTO fragments "
            "(id, content_hash, type, domain, title, url, source, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (fragment_id, content_hash, ftype, domain, title, url, source, created_at),
        )
        con.commit()
