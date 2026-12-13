"""SQLite storage for users, saved farms and analysis history (stdlib only)."""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

from .config import settings

_SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    phone           TEXT    NOT NULL UNIQUE,
    password_hash   TEXT    NOT NULL,
    district_id     TEXT,
    language        TEXT    NOT NULL DEFAULT 'bn',
    token_version   INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    last_login_at   TEXT
);

CREATE TABLE IF NOT EXISTS farms (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id            INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name               TEXT    NOT NULL,
    district_id        TEXT    NOT NULL,
    upazila_key        TEXT,
    union_id           TEXT,
    land_area_bigha    REAL    NOT NULL,
    past_crop          TEXT    NOT NULL,
    monoculture_years  INTEGER NOT NULL,
    priority           TEXT    NOT NULL,
    created_at         TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at         TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_farms_user ON farms(user_id);

CREATE TABLE IF NOT EXISTS analyses (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    farm_id       INTEGER REFERENCES farms(id) ON DELETE SET NULL,
    request_json  TEXT    NOT NULL,
    summary_json  TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_analyses_user ON analyses(user_id, created_at DESC);
"""

_init_lock = threading.Lock()
_initialized_paths: set = set()


def _connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=10, isolation_level=None)  # autocommit; explicit tx below
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def init_db(path: Optional[Path] = None) -> None:
    db_path = Path(path or settings.database_path)
    with _init_lock:
        if str(db_path) in _initialized_paths:
            return
        conn = _connect(db_path)
        try:
            conn.executescript(_SCHEMA)
        finally:
            conn.close()
        _initialized_paths.add(str(db_path))


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    db_path = Path(settings.database_path)
    init_db(db_path)
    conn = _connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    with get_conn() as conn:
        conn.execute("BEGIN")
        try:
            yield conn
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
