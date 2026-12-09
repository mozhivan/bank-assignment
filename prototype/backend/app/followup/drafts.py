"""The Draft store (plan §5.7, FR-040, FR-041): everything a Follow-up produces stays in
`assistant.drafts` until the owning RM decides. A batch is one Call Report, its Tasks and one email."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from pydantic import ValidationError
from sqlalchemy import func, select, update

from app.db.engines import Databases
from app.db.models.assistant import Draft, DraftEdit
from app.errors import ApiError
from app.schemas.followup import DRAFT_PAYLOADS, EDITABLE_FIELDS, CallReportPayload, FollowUpDrafts, TaskPayload

KIND_ORDER = {"call_report": 0, "task": 1, "email": 2}


@dataclass(frozen=True)
class Batch:
    batch_id: uuid.UUID
    owner_id: uuid.UUID
    customer_id: uuid.UUID
    trace_id: str | None
    drafts: list[Draft]  # call report, tasks in drafting order, email

    @property
    def status(self) -> str:
        statuses = {d.status for d in self.drafts}
        return statuses.pop() if len(statuses) == 1 else "mixed"

    def of_kind(self, kind: str) -> list[Draft]:
        return [d for d in self.drafts if d.kind == kind]


def _session(databases: Databases):
    return databases.session_factories["assistant"]()


async def save_batch(databases: Databases, batch_id: uuid.UUID, drafts: FollowUpDrafts, owner_id: uuid.UUID, trace_id: str | None) -> None:
    payloads: list[tuple[str, dict[str, Any]]] = [
        ("call_report", CallReportPayload(
            **drafts.call_report.model_dump(), meeting_date=drafts.meeting_date, contact_ids=drafts.contact_ids
        ).model_dump(mode="json")),
        *[("task", TaskPayload(**t.model_dump(), position=i).model_dump(mode="json")) for i, t in enumerate(drafts.tasks)],
        ("email", drafts.email.model_dump(mode="json")),
    ]
    async with _session(databases) as db, db.begin():
        db.add_all(
            Draft(batch_id=batch_id, kind=kind, payload=payload, owner_id=owner_id, customer_id=drafts.customer_id, trace_id=trace_id)
            for kind, payload in payloads
        )


async def load_batch(databases: Databases, batch_id: uuid.UUID) -> Batch | None:
    async with _session(databases) as db:
        rows = list((await db.execute(select(Draft).where(Draft.batch_id == batch_id))).scalars())
    if not rows:
        return None
    rows.sort(key=lambda d: (KIND_ORDER[d.kind], d.payload.get("position", 0)))
    first = rows[0]
    return Batch(batch_id, first.owner_id, first.customer_id, first.trace_id, rows)


async def list_batches(databases: Databases, owner_ids: list[uuid.UUID], status: str | None) -> list[Batch]:
    """The batches of these owners, newest first, optionally only those in one status."""
    query = select(Draft.batch_id, func.min(Draft.created_at).label("created")).where(Draft.owner_id.in_(owner_ids))
    if status:
        query = query.where(Draft.status == status)
    query = query.group_by(Draft.batch_id).order_by(func.min(Draft.created_at).desc(), Draft.batch_id)
    async with _session(databases) as db:
        ids = [batch_id for batch_id, _ in (await db.execute(query)).all()]
    batches = [await load_batch(databases, i) for i in ids]
    return [b for b in batches if b is not None]


def validated_changes(draft: Draft, changes: dict[str, Any]) -> dict[str, Any]:
    """The new payload for a Draft after the RM's changes, checked against its kind's fields and
    schema (FR-041). Raises 422 for anything else."""
    unknown = set(changes) - EDITABLE_FIELDS[draft.kind]
    if unknown:
        raise ApiError(422, "invalid_edit", f"These fields of a {draft.kind} Draft can't be edited: {', '.join(sorted(unknown))}.")
    try:
        return DRAFT_PAYLOADS[draft.kind].model_validate({**draft.payload, **changes}).model_dump(mode="json")
    except ValidationError as error:
        fields = sorted({".".join(str(p) for p in e["loc"]) for e in error.errors()})
        raise ApiError(422, "invalid_edit", f"Check these fields: {', '.join(fields)}.") from None


async def save_edits(databases: Databases, edits: dict[uuid.UUID, dict[str, Any]], drafts: dict[uuid.UUID, Draft]) -> dict[uuid.UUID, list[str]]:
    """Store the new payloads and one `draft_edits` row per changed field. Returns the changed
    fields by Draft."""
    changed: dict[uuid.UUID, list[str]] = {}
    async with _session(databases) as db, db.begin():
        for draft_id, payload in edits.items():
            old = drafts[draft_id].payload
            fields = sorted(k for k in payload if payload.get(k) != old.get(k))
            if not fields:
                continue
            changed[draft_id] = fields
            db.add_all(DraftEdit(draft_id=draft_id, field=f, old=old.get(f), new=payload[f]) for f in fields)
            await db.execute(update(Draft).where(Draft.id == draft_id, Draft.status == "pending").values(payload=payload))
    return changed


async def mark_decided(
    databases: Databases, batch_id: uuid.UUID, status: str, decided_by: uuid.UUID, decided_at: datetime | None = None
) -> int:
    """Pending Drafts of the batch become `status`. Returns how many changed."""
    async with _session(databases) as db, db.begin():
        result = await db.execute(
            update(Draft)
            .where(Draft.batch_id == batch_id, Draft.status == "pending")
            .values(status=status, decided_by=decided_by, decided_at=decided_at or datetime.now(UTC))
        )
    return result.rowcount


async def pending_batch_ids(databases: Databases) -> list[uuid.UUID]:
    async with _session(databases) as db:
        rows = await db.execute(select(Draft.batch_id).where(Draft.status == "pending").distinct())
    return [r for (r,) in rows]
