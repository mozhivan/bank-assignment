"""Reading and nudging the test databases directly, for what the API doesn't expose: the audit
log (FR-061), saved trace steps, and session times that a test moves back to check idle expiry
(FR-007)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import text

from app.config import Settings
from app.db.engines import job_engine


async def fetch(settings: Settings, database: str, sql: str, **params: Any) -> list[dict[str, Any]]:
    async with job_engine(settings, database) as engine, engine.connect() as conn:
        return [dict(row) for row in (await conn.execute(text(sql), params)).mappings()]


async def execute(settings: Settings, database: str, sql: str, **params: Any) -> None:
    async with job_engine(settings, database) as engine, engine.begin() as conn:
        await conn.execute(text(sql), params)


async def audit_events(settings: Settings, action: str | None = None) -> list[dict[str, Any]]:
    """The audit log in insertion order, optionally only one action."""
    where = "WHERE action = :action" if action else ""
    return await fetch(settings, "assistant", f"SELECT * FROM audit_events {where} ORDER BY at, id", action=action)


async def saved_steps(settings: Settings, trace_id: str) -> list[dict[str, Any]]:
    """The steps of a saved reasoning trace, as stored."""
    [row] = await fetch(settings, "assistant", "SELECT steps FROM traces WHERE trace_id = :t", t=trace_id)
    return row["steps"]
