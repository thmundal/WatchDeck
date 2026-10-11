from __future__ import annotations

import json
import sqlite3
import threading
import time
from typing import Any

from app.config import get_settings

_lock = threading.Lock()

_SCHEMA = """
CREATE TABLE IF NOT EXISTS cache (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS watchlist (
    title_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    poster TEXT,
    added_at TEXT NOT NULL
);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(get_settings().db_path, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _lock, _connect() as conn:
        conn.executescript(_SCHEMA)


def cache_key(endpoint: str, region: str, **params: Any) -> str:
    parts = [endpoint, region] + [f"{k}={params[k]}" for k in sorted(params)]
    return "|".join(parts)


def cache_get(key: str) -> Any | None:
    with _lock, _connect() as conn:
        row = conn.execute(
            "SELECT value, expires_at FROM cache WHERE key = ?", (key,)
        ).fetchone()
    if row is None:
        return None
    if row["expires_at"] < time.time():
        return None
    return json.loads(row["value"])


def cache_set(key: str, value: Any, ttl: int | None = None) -> None:
    ttl = ttl if ttl is not None else get_settings().cache_ttl_seconds
    payload = json.dumps(value)
    with _lock, _connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO cache (key, value, expires_at) VALUES (?, ?, ?)",
            (key, payload, time.time() + ttl),
        )


def watchlist_all() -> list[dict]:
    with _lock, _connect() as conn:
        rows = conn.execute(
            "SELECT title_id, title, poster, added_at FROM watchlist "
            "ORDER BY added_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def watchlist_add(title_id: str, title: str, poster: str | None) -> dict:
    added_at = time.strftime("%Y-%m-%dT%H:%M:%S")
    with _lock, _connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO watchlist (title_id, title, poster, added_at) "
            "VALUES (?, ?, ?, ?)",
            (title_id, title, poster, added_at),
        )
    return {
        "title_id": title_id,
        "title": title,
        "poster": poster,
        "added_at": added_at,
    }


def watchlist_remove(title_id: str) -> bool:
    with _lock, _connect() as conn:
        cur = conn.execute("DELETE FROM watchlist WHERE title_id = ?", (title_id,))
        return cur.rowcount > 0
