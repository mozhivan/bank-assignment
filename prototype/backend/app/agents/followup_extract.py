"""The extraction half of Post-Meeting Follow-up (plan §5.5, FR-032 to FR-035): the
`GuardInput`, `Extract` and `Normalise` steps. T-044's workflow runs them as executors before it
pauses for the RM's decision; `extract_followup` runs all three in order.

- GuardInput: the notes are screened for injection and masked before any model call (AS-4.7).
- Extract: the Follow-up agent returns a `FollowUpExtraction`, checked against its schema
  (FR-054). The mock answers a sample's notes with its script and any others with the heuristic
  extractor (FR-032). Masked values are put back for the RM, who may see them (FR-050).
- Normalise: due dates resolved against the meeting date (FR-034; a task with no date gets a week),
  the RM as every task's owner, Sales Opportunities linked to RD-06 to RD-09 (FR-033), and the
  email addressed to the first selected Contact (FR-035).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, Any

from agent_framework import BaseChatClient

from app.adapters.crm import ContactRecord, CrmAdapter, CustomerProfile
from app.agents.runner import build_agent, run_structured
from app.config import Settings
from app.db.engines import Databases
from app.errors import ApiError
from app.followup.products import link_product
from app.followup.prompt import extraction_prompt
from app.followup.samples import notes_sha256
from app.guardrails.pipeline import GuardrailPipeline
from app.llm.heuristics import resolve_due_date
from app.schemas.followup import (
    CallReport,
    FollowUpDrafts,
    FollowUpEmail,
    FollowUpRequest,
    FollowUpTask,
    SalesOpportunity,
)
from app.schemas.llm import FollowUpExtraction
from app.tracing.recorder import current_recorder

if TYPE_CHECKING:
    from app.auth.principal import Principal

FOLLOWUP_INSTRUCTIONS = (
    "You turn a Relationship Manager's Meeting Notes into Drafts: a Call Report (summary, Customer needs, Sales "
    "Opportunities, risks), Follow-up Tasks with their due dates as written in the notes, and a follow-up email to "
    "the Contact. The email has the meeting summary and the agreed next steps only, never risks or internal notes. "
    "Use only what the notes say."
)
DEFAULT_DUE = timedelta(days=7)


@dataclass(frozen=True)
class FollowUpContext:
    customer: CustomerProfile
    contacts: list[ContactRecord]  # those selected, in the order given
    rm_id: uuid.UUID
    rm_name: str


async def prepare(databases: Databases, principal: Principal, request: FollowUpRequest) -> FollowUpContext:
    """The Customer (refused and audited if outside the Portfolio) and the selected Contacts."""
    customer = await CrmAdapter(databases).customer(principal, request.customer_id)
    by_id = {c.id: c for c in customer.contacts}
    if unknown := [str(i) for i in request.contact_ids if i not in by_id]:
        raise ApiError(400, "bad_request", f"These Contacts don't belong to the Customer: {', '.join(unknown)}.")
    return FollowUpContext(customer, [by_id[i] for i in request.contact_ids], principal.user_id, principal.display_name)


async def guard_input(guards: GuardrailPipeline, notes: str) -> str:
    return await guards.screen_input(notes, name="meeting_notes")


def _restored(guards: GuardrailPipeline, value: Any) -> Any:
    if isinstance(value, str):
        return guards.restore(value)
    if isinstance(value, list):
        return [_restored(guards, v) for v in value]
    if isinstance(value, dict):
        return {k: _restored(guards, v) for k, v in value.items()}
    return value


async def extract(
    chat_client: BaseChatClient, guards: GuardrailPipeline, context: FollowUpContext, request: FollowUpRequest, masked_notes: str
) -> FollowUpExtraction:
    agent = build_agent(chat_client, name="followup", instructions=FOLLOWUP_INSTRUCTIONS)
    primary = context.contacts[0]
    prompt = extraction_prompt(
        customer_name=context.customer.trade_name, meeting_date=request.meeting_date,
        attendees=[c.name for c in context.contacts], rm_name=context.rm_name, notes=masked_notes,
    )
    extraction = await run_structured(
        agent, prompt, FollowUpExtraction, guards,
        metadata={
            "task": "followup_extract",
            "notes_sha256": notes_sha256(request.notes),
            "meeting_date": request.meeting_date.isoformat(),
            "customer_name": context.customer.trade_name,
            "contact_name": primary.name,
            "rm_name": context.rm_name,
        },
    )
    return FollowUpExtraction.model_validate(_restored(guards, extraction.model_dump(mode="json")))


def normalise(extraction: FollowUpExtraction, context: FollowUpContext, request: FollowUpRequest) -> FollowUpDrafts:
    tasks = []
    for t in extraction.tasks:
        resolved = resolve_due_date(t.due_text, request.meeting_date) if t.due_text else None
        due = resolved or t.due_date or request.meeting_date + DEFAULT_DUE
        tasks.append(FollowUpTask(
            description=t.description, due_text=t.due_text, due_date=due, due_date_from_notes=resolved is not None,
            owner_id=context.rm_id, owner_name=context.rm_name,
        ))
    opportunities = []
    for o in extraction.call_report.sales_opportunities:
        link = link_product(f"{o.product_hint} {o.description}")
        opportunities.append(SalesOpportunity(
            description=o.description, product_hint=o.product_hint,
            product=link.product if link else None, doc_id=link.doc_id if link else None,
        ))
    primary = context.contacts[0]
    drafts = FollowUpDrafts(
        customer_id=context.customer.id,
        meeting_date=request.meeting_date,
        contact_ids=[c.id for c in context.contacts],
        call_report=CallReport(
            summary=extraction.call_report.summary, customer_needs=extraction.call_report.customer_needs,
            sales_opportunities=opportunities, risks=extraction.call_report.risks,
        ),
        tasks=tasks,
        email=FollowUpEmail(
            to_contact_id=primary.id, to_name=primary.name, to_email=primary.email,
            subject=extraction.email.subject, body=extraction.email.body,
        ),
    )
    if recorder := current_recorder():
        recorder.add(
            "rule", "normalise_drafts", input_summary=f"{len(tasks)} tasks, {len(opportunities)} Sales Opportunities",
            output_summary=", ".join(f"{t.due_text or 'no date'} → {t.due_date.isoformat()}" for t in tasks) or "no tasks",
            passed=True,
            detail={
                "meeting_date": request.meeting_date.isoformat(),
                "due_dates": [
                    {"due_text": t.due_text, "due_date": t.due_date.isoformat(), "from_notes": t.due_date_from_notes}
                    for t in tasks
                ],
                "products": [{"product_hint": o.product_hint, "product": o.product, "doc_id": o.doc_id} for o in opportunities],
            },
        )
    return drafts


async def extract_followup(
    databases: Databases, settings: Settings, chat_client: BaseChatClient, principal: Principal, request: FollowUpRequest
) -> FollowUpDrafts:
    """GuardInput → Extract → Normalise, inside the caller's recorded trace. Raises
    GuardrailBlocked when the notes or the model's output are blocked."""
    context = await prepare(databases, principal, request)
    guards = GuardrailPipeline(databases, settings, principal.user_id)
    masked = await guard_input(guards, request.notes)
    extraction = await extract(chat_client, guards, context, request, masked)
    return normalise(extraction, context, request)
