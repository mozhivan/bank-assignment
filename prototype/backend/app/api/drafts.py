"""Drafts and the RM's decision (plan §5.7, §7; FR-040 to FR-044, AS-4.4 to AS-4.6, AS-4.8).

An RM reads and decides their own batches; a Team Lead reads the team's but never decides
(`AccessPolicy.can_decide_draft`). A decision is taken under a lock on the batch, so two at once
can't both act: the second finds it decided and gets 409. A batch the CRM already holds (a commit
that stopped before marking its Drafts) is finished as approved, never rejected.
"""

from __future__ import annotations

import uuid
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict
from sqlalchemy import text

from app.access.policy import AccessPolicy
from app.adapters.crm import CrmAdapter
from app.agents.followup_workflow import resume_with_decision
from app.audit.writer import record_audit
from app.auth.dependencies import AppDatabases
from app.auth.principal import CurrentPrincipal, Principal
from app.db.engines import Databases
from app.errors import ApiError
from app.followup.drafts import Batch, list_batches, load_batch, save_edits, validated_changes
from app.followup.reconcile import finish_committed
from app.guardrails.access import refuse
from app.schemas.api import Batch as BatchView, Batches

router = APIRouter(tags=["drafts"])


class DraftEditIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    draft_id: uuid.UUID
    changes: dict[str, Any]


class ApproveIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    edits: list[DraftEditIn] = []


async def batch_view(databases: Databases, principal: Principal, batch: Batch) -> dict[str, Any]:
    customers = {c.id: c for c in await CrmAdapter(databases).portfolio(principal)}
    customer = customers.get(batch.customer_id)
    return {
        "batch_id": str(batch.batch_id),
        "status": batch.status,
        "owner_id": str(batch.owner_id),
        "customer": {"id": str(batch.customer_id), "code": customer.code if customer else None,
                     "trade_name": customer.trade_name if customer else None},
        "trace_id": batch.trace_id,
        "created_at": batch.drafts[0].created_at.isoformat(),
        "can_decide": batch.status == "pending" and AccessPolicy.can_decide_draft(principal, batch.owner_id),
        "drafts": [
            {
                "id": str(d.id), "kind": d.kind, "status": d.status, "payload": d.payload,
                "decided_at": d.decided_at.isoformat() if d.decided_at else None,
                "decided_by": str(d.decided_by) if d.decided_by else None,
            }
            for d in batch.drafts
        ],
    }


async def _visible_batch(databases: Databases, principal: Principal, batch_id: uuid.UUID) -> Batch:
    batch = await load_batch(databases, batch_id)
    if batch is None:
        raise ApiError(404, "not_found", "There are no such Drafts.")
    if not AccessPolicy.can_see_records_of(principal, batch.owner_id):
        raise await refuse(databases, principal, f"batch:{batch_id}", "drafts")
    return batch


@router.get("/drafts", response_model=Batches)
async def drafts(
    principal: CurrentPrincipal,
    databases: AppDatabases,
    status: Literal["pending", "approved", "rejected"] | None = None,
    rm_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Batches, newest first: an RM's own, or for a Team Lead the team's (or one RM's)."""
    if rm_id is not None and not AccessPolicy.can_see_records_of(principal, rm_id):
        raise await refuse(databases, principal, f"rm:{rm_id}", "drafts")
    batches = await list_batches(databases, AccessPolicy.owners_in_view(principal, rm_id), status)
    views = [await batch_view(databases, principal, b) for b in batches]
    return {"batches": [{k: v for k, v in view.items() if k != "drafts"} for view in views]}


@router.get("/drafts/{batch_id}", response_model=BatchView)
async def batch(batch_id: uuid.UUID, principal: CurrentPrincipal, databases: AppDatabases) -> dict[str, Any]:
    return await batch_view(databases, principal, await _visible_batch(databases, principal, batch_id))


async def _decide(databases: Databases, principal: Principal, batch_id: uuid.UUID, approved: bool, edits: list[DraftEditIn]) -> dict[str, Any]:
    async with databases.session_factories["assistant"]() as lock, lock.begin():
        await lock.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:b, 0))"), {"b": str(batch_id)})
        current = await _visible_batch(databases, principal, batch_id)
        if not AccessPolicy.can_decide_draft(principal, current.owner_id):
            raise await refuse(databases, principal, f"batch:{batch_id}", "approve" if approved else "reject")
        if current.status != "pending":
            raise ApiError(409, "already_decided", f"These Drafts were already {current.status}.")
        if committed := await CrmAdapter(databases).committed_batches([batch_id]):
            # The CRM has it: a commit stopped before marking the Drafts. Finish it; it can't be undone.
            await finish_committed(databases, batch_id, committed[batch_id])
            if not approved:
                raise ApiError(409, "already_decided", "These Drafts were already approved.")
            decided = await load_batch(databases, batch_id)
            assert decided is not None
            return await batch_view(databases, principal, decided)
        if approved and edits:
            drafts = {d.id: d for d in current.drafts}
            if unknown := [str(e.draft_id) for e in edits if e.draft_id not in drafts]:
                raise ApiError(422, "invalid_edit", f"These Drafts aren't in the batch: {', '.join(unknown)}.")
            payloads = {e.draft_id: validated_changes(drafts[e.draft_id], e.changes) for e in edits}
            await _check_contacts(databases, principal, current, payloads)
            for draft_id, fields in (await save_edits(databases, payloads, drafts)).items():
                await record_audit(
                    databases, action="draft_edited", outcome="success", user_id=principal.user_id,
                    target=f"draft:{draft_id}", detail={"batch_id": str(batch_id), "fields": fields},
                )
        await resume_with_decision(databases, principal, batch_id, approved)
    decided = await load_batch(databases, batch_id)
    assert decided is not None
    return await batch_view(databases, principal, decided)


async def _check_contacts(databases: Databases, principal: Principal, batch: Batch, payloads: dict[uuid.UUID, dict[str, Any]]) -> None:
    """An email may only go to a Contact of the batch's Customer; the address follows the Contact."""
    for draft in batch.of_kind("email"):
        payload = payloads.get(draft.id)
        if payload is None or payload["to_contact_id"] == draft.payload["to_contact_id"]:
            continue
        contacts = {str(c.id): c for c in await CrmAdapter(databases).contacts(principal, batch.customer_id)}
        contact = contacts.get(payload["to_contact_id"])
        if contact is None:
            raise ApiError(422, "invalid_edit", "The email can only go to a Contact of this Customer.")
        payload.update(to_name=contact.name, to_email=contact.email)


@router.post("/drafts/{batch_id}/approve", response_model=BatchView)
async def approve(batch_id: uuid.UUID, body: ApproveIn, principal: CurrentPrincipal, databases: AppDatabases) -> dict[str, Any]:
    """Apply the RM's edits, then write the batch to the CRM and the outbox together (FR-041, FR-042)."""
    return await _decide(databases, principal, batch_id, approved=True, edits=body.edits)


@router.post("/drafts/{batch_id}/reject", response_model=BatchView)
async def reject(batch_id: uuid.UUID, principal: CurrentPrincipal, databases: AppDatabases) -> dict[str, Any]:
    """Mark the batch rejected; nothing reaches the CRM or the outbox (FR-043)."""
    return await _decide(databases, principal, batch_id, approved=False, edits=[])
