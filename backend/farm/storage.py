"""SQLite persistence for farm plots and reminder tasks."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.config import ROOT_DIR

DB_PATH = Path(ROOT_DIR) / "backend" / "data" / "raitha.db"
_initialized = False


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    global _initialized
    if _initialized:
        return
    with _connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS farm_plots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_id TEXT NOT NULL,
                crop TEXT NOT NULL,
                crop_key TEXT NOT NULL,
                area_acres REAL,
                location TEXT NOT NULL,
                stage TEXT NOT NULL DEFAULT 'planning',
                sowing_date TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS farm_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plot_id INTEGER NOT NULL,
                farmer_id TEXT NOT NULL,
                kind TEXT NOT NULL,
                due_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                detail TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY (plot_id) REFERENCES farm_plots(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_farm_plots_farmer ON farm_plots(farmer_id);
            CREATE INDEX IF NOT EXISTS idx_farm_tasks_farmer ON farm_tasks(farmer_id);
            CREATE INDEX IF NOT EXISTS idx_farm_tasks_plot ON farm_tasks(plot_id);
            """
        )
    _initialized = True


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def replace_farm(farmer_id: str, plot: dict[str, Any], tasks: list[dict[str, Any]]) -> int:
    """Replace the farmer's active plan with a new plot and its tasks."""
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM farm_tasks WHERE farmer_id = ?", (farmer_id,))
        conn.execute("DELETE FROM farm_plots WHERE farmer_id = ?", (farmer_id,))
        cursor = conn.execute(
            """
            INSERT INTO farm_plots
                (farmer_id, crop, crop_key, area_acres, location, stage, sowing_date, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                farmer_id,
                plot["crop"],
                plot["crop_key"],
                plot.get("area_acres"),
                plot["location"],
                plot.get("stage", "planning"),
                plot["sowing_date"],
                _now(),
            ),
        )
        plot_id = int(cursor.lastrowid)
        for task in tasks:
            conn.execute(
                """
                INSERT INTO farm_tasks
                    (plot_id, farmer_id, kind, due_date, status, detail, created_at)
                VALUES (?, ?, ?, ?, 'pending', ?, ?)
                """,
                (
                    plot_id,
                    farmer_id,
                    task["kind"],
                    task["due_date"],
                    task.get("detail", ""),
                    _now(),
                ),
            )
    return plot_id


def get_farm(farmer_id: str) -> dict[str, Any] | None:
    init_db()
    with _connect() as conn:
        plot_row = conn.execute(
            "SELECT * FROM farm_plots WHERE farmer_id = ? ORDER BY id DESC LIMIT 1",
            (farmer_id,),
        ).fetchone()
        if plot_row is None:
            return None
        tasks = conn.execute(
            "SELECT * FROM farm_tasks WHERE farmer_id = ? ORDER BY due_date ASC, id ASC",
            (farmer_id,),
        ).fetchall()
    plot = dict(plot_row)
    plot["tasks"] = [dict(row) for row in tasks]
    return plot


def complete_task(task_id: int, farmer_id: str) -> bool:
    init_db()
    with _connect() as conn:
        cursor = conn.execute(
            """
            UPDATE farm_tasks
               SET status = 'done', completed_at = ?
             WHERE id = ? AND farmer_id = ? AND status = 'pending'
            """,
            (_now(), task_id, farmer_id),
        )
    return cursor.rowcount > 0


def set_plot_stage(farmer_id: str, stage: str, sowing_date: str) -> None:
    """Update the growing stage and the real sowing date after sowing is done."""
    init_db()
    with _connect() as conn:
        conn.execute(
            "UPDATE farm_plots SET stage = ?, sowing_date = ? WHERE farmer_id = ?",
            (stage, sowing_date, farmer_id),
        )


def replace_pending_tasks(farmer_id: str, plot_id: int, tasks: list[dict[str, Any]]) -> None:
    """Drop only pending tasks and insert a fresh set, keeping done history."""
    init_db()
    with _connect() as conn:
        conn.execute(
            "DELETE FROM farm_tasks WHERE farmer_id = ? AND status = 'pending'",
            (farmer_id,),
        )
        for task in tasks:
            conn.execute(
                """
                INSERT INTO farm_tasks
                    (plot_id, farmer_id, kind, due_date, status, detail, created_at)
                VALUES (?, ?, ?, ?, 'pending', ?, ?)
                """,
                (
                    plot_id,
                    farmer_id,
                    task["kind"],
                    task["due_date"],
                    task.get("detail", ""),
                    _now(),
                ),
            )


def move_task(task_id: int, due_date: str, detail: str | None = None) -> None:
    init_db()
    with _connect() as conn:
        if detail is None:
            conn.execute(
                "UPDATE farm_tasks SET due_date = ? WHERE id = ? AND status = 'pending'",
                (due_date, task_id),
            )
        else:
            conn.execute(
                "UPDATE farm_tasks SET due_date = ?, detail = ? WHERE id = ? AND status = 'pending'",
                (due_date, detail, task_id),
            )


def clear_farm(farmer_id: str) -> None:
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM farm_tasks WHERE farmer_id = ?", (farmer_id,))
        conn.execute("DELETE FROM farm_plots WHERE farmer_id = ?", (farmer_id,))
