"""The audit log (FR-061, plan §5.9): one insert-only row per event, stamped with the request's
trace ID (NFR-006). Each event commits in its own transaction, so it stays recorded even when the
request that caused it fails or is refused."""

from __future__ import annotations

import uuid
from typing import Any

from app.db.engines import Databases
from app.db.models.assistant import AuditEvent
from app.tracing.otel import current_trace_id


async def record_audit(
    databases: Databases,
    *,
    action: str,
    outcome: str,
    user_id: uuid.UUID | None = None,
    target: str | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    event = AuditEvent(
        trace_id=current_trace_id(),
        user_id=user_id,
        action=action,
        target=target,
        outcome=outcome,
        detail=detail or {},
    )
    async with databases.session_factories["assistant"]() as db, db.begin():
        db.add(event)
