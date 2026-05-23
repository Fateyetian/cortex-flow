from __future__ import annotations

import sqlite3
from pathlib import Path

from src.config import settings


_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS fragments (
    id          TEXT PRIMARY KEY,
    content_hash TEXT UNIQUE NOT NULL,
    type        TEXT NOT NULL,
    domain      TEXT,
    title       TEXT,
    url         TEXT,
    created_at  TEXT NOT NULL,
    processed   INTEGER NOT NULL DEFAULT 0
);
"""


def _conn() -> sqlite3.Connection:
    db = settings.db_path
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db))
    conn.execute(_CREATE_SQL)
    conn.commit()
    return conn


def is_duplicate(content_hash: str) -> bool:
    with _conn() as conn:
        row = conn.execute(
            "SELECT 1 FROM fragments WHERE content_hash = ?", (content_hash,)
        ).fetchone()
        return row is not None


def record(fragment_id: str, content_hash: str, ftype: str, domain: str | None,
           title: str, url: str | None, created_at: str) -> None:
    with _conn() as conn:
        conn.execute(
            """INSERT OR IGNORE INTO fragments
               (id, content_hash, type, domain, title, url, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (fragment_id, content_hash, ftype, domain, title, url, created_at),
        )
        conn.commit()
