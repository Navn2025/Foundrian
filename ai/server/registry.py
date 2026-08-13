# A lightweight run registry — separate from ai/checkpoints.db (LangGraph's
# own state, keyed by thread_id) because the checkpointer has no friendly
# "list every thread and its status" API. This is just enough bookkeeping
# for the UI's run list / resume-after-restart flow: one row per run_id,
# updated as server/runs.py's background task progresses.
#
# A single shared aiosqlite connection, same pattern as config.py's
# AsyncSqliteSaver — fine for a local, single-process dev server; aiosqlite
# serializes commands on one connection via its own background thread, so
# concurrent runs writing status updates don't corrupt each other.

from datetime import datetime, timezone
from pathlib import Path

import aiosqlite

_DB_PATH = Path(__file__).parent.parent / "runs.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    idea TEXT NOT NULL,
    status TEXT NOT NULL,
    current_question TEXT,
    startup_name TEXT,
    error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""

_conn: aiosqlite.Connection | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def setup() -> None:
    global _conn
    if _conn is not None:
        return
    _conn = await aiosqlite.connect(str(_DB_PATH))
    _conn.row_factory = aiosqlite.Row
    await _conn.execute(_SCHEMA)
    await _conn.commit()


async def close() -> None:
    global _conn
    if _conn is not None:
        await _conn.close()
        _conn = None


async def create_run(run_id: str, idea: str) -> None:
    now = _now()
    await _conn.execute(
        "INSERT INTO runs (run_id, idea, status, current_question, startup_name, error, created_at, updated_at) "
        "VALUES (?, ?, 'running', NULL, NULL, NULL, ?, ?)",
        (run_id, idea, now, now),
    )
    await _conn.commit()


async def mark_running(run_id: str) -> None:
    await _conn.execute(
        "UPDATE runs SET status = 'running', current_question = NULL, updated_at = ? WHERE run_id = ?",
        (_now(), run_id),
    )
    await _conn.commit()


async def mark_waiting(run_id: str, question: str) -> None:
    await _conn.execute(
        "UPDATE runs SET status = 'waiting_for_input', current_question = ?, updated_at = ? WHERE run_id = ?",
        (question, _now(), run_id),
    )
    await _conn.commit()


async def mark_finished(run_id: str, startup_name: str | None) -> None:
    await _conn.execute(
        "UPDATE runs SET status = 'finished', current_question = NULL, startup_name = ?, updated_at = ? WHERE run_id = ?",
        (startup_name, _now(), run_id),
    )
    await _conn.commit()


async def mark_error(run_id: str, error: str) -> None:
    await _conn.execute(
        "UPDATE runs SET status = 'error', error = ?, updated_at = ? WHERE run_id = ?",
        (error, _now(), run_id),
    )
    await _conn.commit()


async def mark_stopped(run_id: str) -> None:
    # Deliberately distinct from mark_error — a user-requested stop isn't a
    # failure, and the frontend shows it differently (no red error banner).
    # Still resumable the same way an errored/crashed run is: the
    # checkpointer already has every node that completed before the
    # cancellation landed, same as a real crash.
    await _conn.execute(
        "UPDATE runs SET status = 'stopped', current_question = NULL, updated_at = ? WHERE run_id = ?",
        (_now(), run_id),
    )
    await _conn.commit()


async def get_run(run_id: str) -> dict | None:
    cursor = await _conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,))
    row = await cursor.fetchone()
    return dict(row) if row else None


async def list_runs() -> list[dict]:
    cursor = await _conn.execute("SELECT * FROM runs ORDER BY created_at DESC")
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]
