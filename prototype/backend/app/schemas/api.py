"""Response models of the routes that used to return plain dicts (plan §7, ticket 48).

They describe the JSON each route already sends, so the OpenAPI schema names every response and
the frontend's types are generated from it (`prototype/frontend/src/lib/api-types.ts`). A route
still builds its dict; FastAPI validates it against the model on the way out.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.alerts.model import AlertType, Severity, Urgency
from app.schemas.followup import CallReportPayload, FollowUpEmail, TaskPayload

DraftStatus = Literal["pending", "approved", "rejected"]


# --- Daily Digest (US-2)


class CustomerRef(BaseModel):
    id: uuid.UUID
    code: str
    trade_name: str


class RmRef(BaseModel):
    id: uuid.UUID
    display_name: str


class DigestAlert(BaseModel):
    alert_type: AlertType
    severity: Severity
    urgency: Urgency
    figures: dict[str, str | int | float]
    rule: str
    severity_weight: float
    urgency_factor: float
    exposure_factor: float
    score: float


class DigestEntry(BaseModel):
    customer: CustomerRef
    priority_score: float
    exposure_aed: float
    alerts: list[DigestAlert]
    reason: str | None
    talking_points: list[str]
    narrative_blocked: bool
    trace_id: str


class Digest(BaseModel):
    as_of: date
    rm: RmRef
    trace_id: str
    built_at: datetime
    portfolio_count: int
    no_action_count: int
    entries: list[DigestEntry]
    cached: bool


# --- Policy & Product Q&A (US-3)


class CatalogueQuestion(BaseModel):
    id: str
    question: str
    label_ar: str
    followups: list[str]


class CatalogueTopic(BaseModel):
    topic: str
    topic_ar: str
    questions: list[CatalogueQuestion]


class Catalogue(BaseModel):
    topics: list[CatalogueTopic]


class Passage(BaseModel):
    passage_id: uuid.UUID
    doc_id: str
    title: str
    version: str
    effective_date: date
    status: str
    section: str
    text: str


class Citation(BaseModel):
    marker: int
    passage_id: uuid.UUID
    doc_id: str
    title: str
    section: str
    version: str
    effective_date: date
    quote: str


# The events of `POST /qa/ask`, a server-sent event stream. OpenAPI can't describe a stream, so
# they are published as named schemas (`QaEvent`) next to the route.


class TokenEvent(BaseModel):
    """`event: token`: the next words of the verified answer."""

    text: str


class CitationsEvent(BaseModel):
    """`event: citations`: how the question ended and the passages the answer cites."""

    outcome: Literal["answered", "not_found"]
    citations: list[Citation]


class FollowupQuestion(BaseModel):
    id: str
    question: str


class FollowupsEvent(BaseModel):
    """`event: followups`: the catalogue's follow-up questions, after an answered question."""

    questions: list[FollowupQuestion]


class ErrorEvent(BaseModel):
    """`event: error`: a guardrail blocked the question or the answer, or something failed."""

    code: Literal["guardrail_blocked", "internal"]
    guardrail: str | None = None
    message: str


class TraceEvent(BaseModel):
    """`event: trace`: always last, the reasoning trace of the question."""

    trace_id: str


QA_EVENTS: dict[str, type[BaseModel]] = {
    "token": TokenEvent,
    "citations": CitationsEvent,
    "followups": FollowupsEvent,
    "error": ErrorEvent,
    "trace": TraceEvent,
}


# --- Post-Meeting Follow-up, Drafts and the Outbox (US-4)


class Sample(BaseModel):
    id: str
    title: str
    profile: str
    notes: str


class Samples(BaseModel):
    samples: list[Sample]


class UploadedNotes(BaseModel):
    filename: str | None
    format: Literal["txt", "vtt"]
    notes: str


class BatchCustomer(BaseModel):
    """`code` and `trade_name` are null when the Customer is outside the reader's Portfolio."""

    id: uuid.UUID
    code: str | None
    trade_name: str | None


class _DraftBase(BaseModel):
    id: uuid.UUID
    status: DraftStatus
    decided_at: datetime | None
    decided_by: uuid.UUID | None


class CallReportDraft(_DraftBase):
    kind: Literal["call_report"]
    payload: CallReportPayload


class TaskDraft(_DraftBase):
    kind: Literal["task"]
    payload: TaskPayload


class EmailDraft(_DraftBase):
    kind: Literal["email"]
    payload: FollowUpEmail


Draft = Annotated[CallReportDraft | TaskDraft | EmailDraft, Field(discriminator="kind")]


class BatchSummary(BaseModel):
    batch_id: uuid.UUID
    status: DraftStatus
    owner_id: uuid.UUID
    customer: BatchCustomer
    trace_id: str | None
    created_at: datetime
    can_decide: bool


class Batch(BatchSummary):
    drafts: list[Draft]


class Batches(BaseModel):
    batches: list[BatchSummary]


class OutboxEmail(BaseModel):
    id: uuid.UUID
    batch_id: uuid.UUID
    rm_id: uuid.UUID
    customer_id: uuid.UUID
    to_name: str
    to_email: str | None
    subject: str
    body: str
    approved_at: datetime


class Outbox(BaseModel):
    emails: list[OutboxEmail]


# --- Knowledge Base (US-6)


class KbDocument(BaseModel):
    """Outside the reader's access levels, only the ID, title and access level are filled."""

    doc_id: str
    title: str
    access_level: Literal["standard", "restricted"]
    viewable: bool
    type: str | None
    format: str | None
    version: str | None
    effective_date: date | None
    status: Literal["effective", "superseded"] | None
    owner_dept: str | None
    passage_count: int | None


class KbDocuments(BaseModel):
    documents: list[KbDocument]


class IngestionFailure(BaseModel):
    source_path: str | None
    reason: str | None


class IngestionRun(BaseModel):
    id: uuid.UUID
    started_at: datetime
    finished_at: datetime | None
    duration_s: float | None
    added: int
    changed: int
    unchanged: int
    failed: int
    quarantined: int
    failures: list[IngestionFailure]


class IngestionRuns(BaseModel):
    runs: list[IngestionRun]
