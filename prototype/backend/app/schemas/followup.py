"""Follow-up Drafts after normalisation (plan §5.5, FR-033 to FR-035): what the RM reviews, edits
and approves. Built from the model's `FollowUpExtraction` with dates resolved, owners assigned,
products linked and the email addressed to the selected Contact."""

from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel, Field

MAX_NOTES_CHARS = 800_000  # the same bound as an uploaded transcript (FR-031)


class FollowUpRequest(BaseModel):
    customer_id: uuid.UUID
    contact_ids: list[uuid.UUID] = Field(min_length=1)
    meeting_date: date
    notes: str = Field(min_length=1, max_length=MAX_NOTES_CHARS)


class SalesOpportunity(BaseModel):
    description: str
    product_hint: str
    product: str | None = None  # linked from RD-06 to RD-09 where one matches
    doc_id: str | None = None


class CallReport(BaseModel):
    summary: str
    customer_needs: list[str]
    sales_opportunities: list[SalesOpportunity]
    risks: list[str]


class FollowUpTask(BaseModel):
    description: str
    due_text: str
    due_date: date
    due_date_from_notes: bool  # False: no date in the notes, so the default (a week after the meeting)
    owner_id: uuid.UUID
    owner_name: str


class FollowUpEmail(BaseModel):
    to_contact_id: uuid.UUID
    to_name: str
    to_email: str | None
    subject: str
    body: str


class FollowUpDrafts(BaseModel):
    customer_id: uuid.UUID
    meeting_date: date
    contact_ids: list[uuid.UUID]
    call_report: CallReport
    tasks: list[FollowUpTask]
    email: FollowUpEmail
