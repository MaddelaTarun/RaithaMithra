"""SQLite persistence for the My Farm module.

The database lives at backend/data/raitha.db by default and is git-ignored.
Schema changes are additive (CREATE TABLE IF NOT EXISTS + PRAGMA user_version);
no destructive migrations.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from backend.config import ROOT_DIR

SCHEMA_VERSION = 1
DEFAULT_DB_PATH = ROOT_DIR / "backend" / "data" / "raitha.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS farmers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT,
    language TEXT NOT NULL DEFAULT 'en',
    location_name TEXT,
    latitude REAL,
    longitude REAL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS farms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES farmers(id),
    name TEXT NOT NULL,
    location_name TEXT,
    latitude REAL,
    longitude REAL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farm_id INTEGER NOT NULL REFERENCES farms(id),
    name TEXT NOT NULL,
    area REAL,
    area_unit TEXT NOT NULL DEFAULT 'acres',
    soil_type TEXT,
    irrigation_method TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS crop_cycles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    field_id INTEGER NOT NULL REFERENCES fields(id),
    crop_name TEXT NOT NULL,
    crop_key TEXT,
    variety TEXT,
    area REAL,
    area_unit TEXT,
    sowing_date TEXT NOT NULL,
    stage TEXT NOT NULL DEFAULT 'sowing',
    irrigation_method TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS stage_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cycle_id INTEGER NOT NULL REFERENCES crop_cycles(id),
    stage TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'manual',
    note TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS soil_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    field_id INTEGER NOT NULL REFERENCES fields(id),
    soil_type TEXT,
    ph REAL,
    organic_carbon REAL,
    nitrogen REAL,
    phosphorus REAL,
    potassium REAL,
    source TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'farmer_reported',
    measured_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weather_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    field_id INTEGER NOT NULL REFERENCES fields(id),
    payload TEXT NOT NULL,
    source TEXT,
    fetched_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL,
    field_id INTEGER,
    cycle_id INTEGER,
    kind TEXT NOT NULL,
    note TEXT,
    image_path TEXT,
    confidence REAL,
    limitations TEXT,
    language TEXT NOT NULL DEFAULT 'en',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER,
    field_id INTEGER,
    cycle_id INTEGER,
    category TEXT NOT NULL,
    title TEXT NOT NULL,
    action TEXT NOT NULL,
    reason TEXT NOT NULL,
    stage TEXT,
    weather_context TEXT,
    source_urls TEXT,
    confidence REAL NOT NULL DEFAULT 0.5,
    valid_until TEXT,
    requires_confirmation INTEGER NOT NULL DEFAULT 1,
    dedupe_key TEXT UNIQUE,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    notification_id TEXT NOT NULL UNIQUE,
    farmer_id INTEGER NOT NULL,
    field_id INTEGER,
    crop_id INTEGER,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'en',
    category TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'normal',
    recommended_action TEXT,
    source_urls TEXT,
    confidence REAL,
    created_at TEXT NOT NULL,
    scheduled_at TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    dedupe_key TEXT UNIQUE,
    read_at TEXT,
    completed_at TEXT,
    snoozed_until TEXT,
    dismissed_at TEXT
);

CREATE TABLE IF NOT EXISTS notification_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    notification_id TEXT NOT NULL,
    action TEXT NOT NULL,
    at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notification_prefs (
    farmer_id INTEGER PRIMARY KEY REFERENCES farmers(id),
    quiet_start TEXT NOT NULL DEFAULT '21:00',
    quiet_end TEXT NOT NULL DEFAULT '06:00',
    enabled_categories TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);
"""


def db_path() -> Path:
    """Resolve the database path at call time so tests can override it."""
    override = os.getenv("RAITHA_DB_PATH", "").strip()
    return Path(override) if override else DEFAULT_DB_PATH


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    target = Path(path) if path else db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db(path: Path | str | None = None) -> None:
    with connect(path) as conn:
        conn.executescript(SCHEMA)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def rows(conn: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def one(conn: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    row = conn.execute(sql, params).fetchone()
    return dict(row) if row else None
