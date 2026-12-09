"""The guardrail pipeline for one request (plan §5.8): every check is recorded as a trace step,
and a blocking result is audited and raised as GuardrailBlocked. Use cases call it at the points
plan §5.8 names; the mock's output goes through it exactly as a real model's would (FR-123)."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from typing import Any, TypeVar

from pydantic import BaseModel

from app.audit.writer import record_audit
from app.config import Settings
from app.db.engines import Databases
from app.guardrails.citations import Citation, CitationVerifier, RetrievedLike
from app.guardrails.injection import InjectionScreen
from app.guardrails.pii import PiiMasker
from app.guardrails.result import GuardrailBlocked, GuardResult
from app.guardrails.schema import SchemaValidator
from app.guardrails.threshold import RelevanceThreshold
from app.guardrails.trace import record_guard
from app.tracing.recorder import current_recorder

T = TypeVar("T")
M = TypeVar("M", bound=BaseModel)


class GuardrailPipeline:
    def __init__(self, databases: Databases, settings: Settings, user_id: uuid.UUID | None) -> None:
        self._databases, self._user_id = databases, user_id
        self.masker = PiiMasker()
        self.injection = InjectionScreen()
        self.citations = CitationVerifier()
        self.threshold = RelevanceThreshold(settings.qa_min_similarity)
        self.schema = SchemaValidator()

    async def enforce(self, result: GuardResult) -> GuardResult:
        """Record the result; audit and raise if it blocks."""
        record_guard(result)
        if result.blocked:
            await record_audit(
                self._databases,
                action="guardrail_blocked",
                outcome="blocked",
                user_id=self._user_id,
                target=result.name,
                detail=result.detail,
            )
            raise GuardrailBlocked(result)
        return result

    async def screen_input(self, text: str, name: str = "user_input") -> str:
        """User-supplied text: recorded masked, screened for injection (blocks before any model
        call), then masked for the model. Returns the masked text."""
        masked, masking = self.masker.mask(text)
        if recorder := current_recorder():
            recorder.add("input", name, input_summary=masked)
        await self.enforce(self.injection.check_input(text))
        await self.enforce(masking)
        return masked

    async def mask(self, text: str) -> str:
        """Any other text bound for the model (Customer data, passages)."""
        masked, result = self.masker.mask(text)
        await self.enforce(result)
        return masked

    def restore(self, text: str) -> str:
        """Model output for the signed-in user, who may see the values (FR-050)."""
        return self.masker.restore(text)

    async def filter_passages(self, passages: Sequence[T], text_of: Callable[[T], str]) -> list[T]:
        kept, result = self.injection.filter_passages(passages, text_of)
        await self.enforce(result)
        return kept

    async def check_relevance(self, best_similarity: float) -> None:
        await self.enforce(self.threshold.check(best_similarity))

    async def verify_citations(self, citations: Sequence[Citation], retrieved: Sequence[RetrievedLike]) -> list[uuid.UUID]:
        ids, result = self.citations.verify(citations, retrieved)
        await self.enforce(result)
        return [i for i in ids if i is not None]

    async def validate(self, schema: type[M], raw: str | dict[str, Any]) -> M:
        value, result = self.schema.validate(schema, raw)
        await self.enforce(result)
        assert value is not None  # a failed validation blocks above
        return value
