"""
core/context_store.py — shared in-memory store with SQLite persistence.
Agents NEVER import each other. All inter-agent data flows through here.
"""

import json
import os
import aiosqlite
from core.logger import log_session, log_error

DB_PATH = "memory/session_db.sqlite"
os.makedirs("memory", exist_ok=True)

_store: dict = {}


async def _init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "CREATE TABLE IF NOT EXISTS store (key TEXT PRIMARY KEY, value TEXT)"
        )
        await db.commit()


async def load_from_db() -> None:
    """Load persisted data from SQLite into memory on startup."""
    await _init_db()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT key, value FROM store") as cursor:
            rows = await cursor.fetchall()
    for key, value in rows:
        try:
            _store[key] = json.loads(value)
        except Exception:
            _store[key] = value
    log_session("context_store", "loaded", f"{len(rows)} keys from SQLite")


async def set(key: str, value) -> None:
    """Write a value to the store and persist it to SQLite."""
    _store[key] = value
    await _init_db()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO store (key, value) VALUES (?, ?)",
            (key, json.dumps(value, default=str))
        )
        await db.commit()


async def get(key: str, default=None):
    """Read a value from the store."""
    return _store.get(key, default)


async def clear_session() -> None:
    """Clear in-memory store and wipe SQLite. Use with caution."""
    _store.clear()
    await _init_db()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM store")
        await db.commit()
    log_session("context_store", "cleared", "in-memory and SQLite")
