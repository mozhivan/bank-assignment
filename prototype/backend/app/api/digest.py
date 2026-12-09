"""GET /api/digest: today's Daily Digest for an RM (plan §5.3, §7; US-2, AS-1.4, FR-015, FR-016).

Built on the first request of the day for each RM and cached in `digest_cache`; every later view
that day, by the RM or their Team Lead, gets the same Digest and trace. Each view is audited
(FR-061). The trace belongs to the RM whose Digest it is.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.agents.digest_workflow import DigestBuild, alert_view, run_digest
from app.alerts.rules import load_rules
from app.audit.writer import record_audit
from app.auth.dependencies import AppDatabases, AppSettings, AssistantDb
from app.auth.principal import CurrentPrincipal
from app.db.models.assistant import DigestCache, User
from app.errors import ApiError
from app.guardrails.access import refuse
from app.tracing.recorder import recording

router = APIRouter(tags=["digest"])


def get_today() -> date:
    """The Digest date: today, in the backend's clock (UTC in the container). Tests override it."""
    return datetime.now(UTC).date()


def _payload(build: DigestBuild, rm: User, as_of: date, trace_id: str) -> dict[str, Any]:
    return {
        "as_of": as_of.isoformat(),
        "rm": {"id": str(rm.id), "display_name": rm.display_name},
        "trace_id": trace_id,
        "built_at": datetime.now(UTC).isoformat(),
        "portfolio_count": build.portfolio_count,
        "no_action_count": build.portfolio_count - len(build.entries),
        "entries": [
            {
                "customer": {"id": str(e.customer.customer_id), "code": e.customer.code, "trade_name": e.customer.trade_name},
                "priority_score": e.customer.priority_score,
                "exposure_aed": e.customer.exposure_aed,
                "alerts": [alert_view(s) for s in e.customer.alerts],
                "reason": e.narrative.reason if e.narrative else None,
                "talking_points": e.narrative.talking_points if e.narrative else [],
                "narrative_blocked": e.narrative is None,
                "trace_id": trace_id,
            }
            for e in build.entries
        ],
    }


@router.get("/digest")
async def get_digest(
    request: Request,
    principal: CurrentPrincipal,
    db: AssistantDb,
    databases: AppDatabases,
    settings: AppSettings,
    as_of: Annotated[date, Depends(get_today)],
    rm_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    if rm_id is None:
        if principal.role == "team_lead":
            raise ApiError(400, "bad_request", "Choose an RM: rm_id is required for a Team Lead.")
        rm_id = principal.user_id
    if rm_id not in principal.rm_ids:
        raise await refuse(databases, principal, f"rm:{rm_id}", "digest")
    rm = await db.get_one(User, rm_id)

    cached = (
        await db.execute(select(DigestCache.payload).where(DigestCache.rm_id == rm_id, DigestCache.as_of_date == as_of))
    ).scalar_one_or_none()
    if cached is None:
        async with recording(databases, kind="digest", user_id=rm_id) as recorder:
            build = await run_digest(
                databases, settings, request.app.state.chat_client, principal, rm_id, as_of, load_rules()
            )
        payload = _payload(build, rm, as_of, recorder.trace_id)
        # Two first requests at once: the first stored Digest wins, and both answer with it.
        await db.execute(
            insert(DigestCache).values(rm_id=rm_id, as_of_date=as_of, payload=payload).on_conflict_do_nothing()
        )
        await db.commit()
        stored = (
            await db.execute(select(DigestCache.payload).where(DigestCache.rm_id == rm_id, DigestCache.as_of_date == as_of))
        ).scalar_one()
        payload, was_cached = stored, stored["trace_id"] != recorder.trace_id
    else:
        payload, was_cached = cached, True

    await record_audit(
        databases, action="digest_viewed", outcome="success", user_id=principal.user_id, target=f"rm:{rm_id}",
        detail={"as_of": as_of.isoformat(), "cached": was_cached, "digest_trace_id": payload["trace_id"]},
    )
    return {**payload, "cached": was_cached}
