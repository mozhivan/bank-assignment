"""GET /api/traces/{trace_id}: a reasoning trace for the trace drawer (plan §5.9, US-5), shown to
its owner and their Team Lead only."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Path
from pydantic import BaseModel

from app.access.policy import AccessPolicy
from app.auth.dependencies import AppDatabases, AssistantDb
from app.auth.principal import CurrentPrincipal
from app.db.models.assistant import Trace
from app.guardrails.access import refuse

router = APIRouter(tags=["traces"])


class TraceView(BaseModel):
    trace_id: str
    kind: str
    user_id: uuid.UUID | None
    started_at: datetime
    duration_ms: int | None
    steps: list[dict[str, Any]]


@router.get("/traces/{trace_id}", response_model=TraceView)
async def get_trace(
    principal: CurrentPrincipal,
    db: AssistantDb,
    databases: AppDatabases,
    trace_id: str = Path(pattern="^[0-9a-f]{32}$"),
) -> TraceView:
    saved = await db.get(Trace, trace_id)
    if saved is None or not AccessPolicy.can_see_records_of(principal, saved.user_id):
        raise await refuse(databases, principal, f"trace:{trace_id}", "trace")
    return TraceView.model_validate(saved, from_attributes=True)
