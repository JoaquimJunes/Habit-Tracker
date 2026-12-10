from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

DEFAULT_DB_PATH = Path.home() / ".local" / "share" / "habit-analytics" / "habits.db"


def get_db_path() -> Path:
    """Return the configured SQLite database path, creating its parent directory."""
    env_path = os.environ.get("HABIT_DB_PATH")
    path = Path(env_path).expanduser() if env_path else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys and Row factory enabled."""
    path = db_path or get_db_path()
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def get_conn(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a committed/rolled-back SQLite connection."""
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS habits (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    category TEXT,
    tracking_type TEXT NOT NULL CHECK (tracking_type IN ('binary', 'quantitative')),
    unit TEXT,
    reference_target REAL,
    target_days_per_week INTEGER NOT NULL DEFAULT 7 CHECK (target_days_per_week BETWEEN 1 AND 7),
    daily_goal REAL,
    weekly_goal_days INTEGER,
    tags TEXT,
    display_order INTEGER NOT NULL DEFAULT 0,
    notifications_enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    archived_at TEXT
);

CREATE TABLE IF NOT EXISTS notification_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS screen_time_daily (
    entry_date TEXT PRIMARY KEY,
    active_seconds INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS habit_entries (
    id TEXT PRIMARY KEY,
    habit_id TEXT NOT NULL REFERENCES habits(id) ON DELETE CASCADE,
    entry_date TEXT NOT NULL,
    value REAL NOT NULL,
    note TEXT,
    updated_at TEXT NOT NULL,
    UNIQUE(habit_id, entry_date)
);

CREATE INDEX IF NOT EXISTS idx_entries_habit_date
    ON habit_entries(habit_id, entry_date);

CREATE INDEX IF NOT EXISTS idx_entries_date
    ON habit_entries(entry_date);

CREATE TABLE IF NOT EXISTS timer_sessions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tag TEXT,
    habit_id TEXT REFERENCES habits(id) ON DELETE SET NULL,
    mode TEXT NOT NULL CHECK (mode IN ('stopwatch', 'countdown')),
    duration_seconds INTEGER NOT NULL CHECK (duration_seconds >= 0),
    target_seconds INTEGER,
    started_at TEXT NOT NULL,
    ended_at TEXT NOT NULL,
    note TEXT
);

CREATE INDEX IF NOT EXISTS idx_timer_sessions_started
    ON timer_sessions(started_at DESC);
"""


def init_db(db_path: Path | None = None) -> None:
    """Initialize database tables and indexes if they do not exist."""
    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(habits)").fetchall()}
        if "notifications_enabled" not in cols:
            conn.execute("ALTER TABLE habits ADD COLUMN notifications_enabled INTEGER NOT NULL DEFAULT 1")
        for col_name, col_type in [
            ("daily_goal", "REAL"),
            ("weekly_goal_days", "INTEGER"),
            ("tags", "TEXT"),
            ("display_order", "INTEGER NOT NULL DEFAULT 0"),
        ]:
            if col_name not in cols:
                conn.execute(f"ALTER TABLE habits ADD COLUMN {col_name} {col_type}")
