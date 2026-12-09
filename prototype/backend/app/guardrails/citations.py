"""Citation verification (FR-052, AS-3.8, plan §5.4): each citation must resolve to a passage
retrieved for this request, in the cited document and section, and contain the quoted text word
for word (whitespace aside). One unresolved citation blocks the whole answer."""

from __future__ import annotations

import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from app.guardrails.result import GuardResult


@dataclass(frozen=True)
class Citation:
    doc_id: str
    section: str
    quote: str


class RetrievedLike(Protocol):
    @property
    def passage_id(self) -> uuid.UUID: ...
    @property
    def doc_id(self) -> str: ...
    @property
    def section_path(self) -> str: ...
    @property
    def text(self) -> str: ...


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class CitationVerifier:
    name = "citation_verifier"

    def verify(
        self, citations: Sequence[Citation], retrieved: Sequence[RetrievedLike]
    ) -> tuple[list[uuid.UUID | None], GuardResult]:
        """The passage ID each citation resolves to (None where it doesn't), and the result."""
        ids = [self._resolve(c, retrieved) for c in citations]
        unresolved = [i for i, pid in enumerate(ids) if pid is None]
        return ids, GuardResult(
            self.name,
            passed=not unresolved,
            blocked=bool(unresolved),
            detail={"citations": len(citations), "unresolved": unresolved},
        )

    @staticmethod
    def _resolve(citation: Citation, retrieved: Sequence[RetrievedLike]) -> uuid.UUID | None:
        quote = _flat(citation.quote)
        for passage in retrieved:
            if (
                passage.doc_id == citation.doc_id
                and passage.section_path == citation.section
                and quote in _flat(passage.text)
            ):
                return passage.passage_id
        return None
