"""Structured-output schemas (plan §5.13, FR-054): what a real model would be asked to fill, and
what the mock must satisfy. Extra fields are refused, so a model can't slip in anything else,
such as Alerts or an order for the Digest (AS-2.4)."""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DigestNarrative(Strict):
    reason: str = Field(min_length=1, max_length=400)
    talking_points: list[str] = Field(min_length=1, max_length=3)


class QaCitation(Strict):
    """A cited Reference Document passage, as the model gives it; the CitationVerifier resolves
    it to a retrieved passage (FR-052)."""

    id: int = Field(ge=1)  # the marker number, [1], [2], ...
    doc_id: str
    section: str
    quote: str = Field(min_length=1)


class QaSentence(Strict):
    text: str = Field(min_length=1)
    citation_ids: list[int] = Field(default_factory=list)


class QaAnswer(Strict):
    sentences: list[QaSentence]
    refused: bool = False
    citations: list[QaCitation] = Field(default_factory=list)

    @model_validator(mode="after")
    def _markers_point_at_citations(self) -> QaAnswer:
        known = {c.id for c in self.citations}
        if len(known) != len(self.citations):
            raise ValueError("citation ids must be unique")
        used = {i for s in self.sentences for i in s.citation_ids}
        if self.citations and not used <= known:
            raise ValueError(f"sentences cite unknown citations: {sorted(used - known)}")
        return self


class SalesOpportunityDraft(Strict):
    product_hint: str
    description: str


class CallReportDraft(Strict):
    summary: str = Field(min_length=1)
    customer_needs: list[str]
    sales_opportunities: list[SalesOpportunityDraft]
    risks: list[str]


class TaskDraft(Strict):
    description: str = Field(min_length=1)
    due_text: str
    due_date: date | None = None
    owner_hint: str | None = None


class EmailDraft(Strict):
    subject: str = Field(min_length=1)
    body: str = Field(min_length=1)


class FollowUpExtraction(Strict):
    call_report: CallReportDraft
    tasks: list[TaskDraft]
    email: EmailDraft
