"""KnowledgeAdapter (plan §5.2): reads over the `knowledge` store for the app. Searches only the
access levels the policy allows (FR-004), and a Restricted Document's passages and metadata stay
out of reach of anyone else; ingestion (`ingestion/`) is the only writer."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import func, select

from app.access.policy import AccessPolicy
from app.adapters.base import Adapter, Record
from app.config import Settings
from app.db.engines import Databases
from app.db.models.knowledge import Document, IngestionItem, IngestionRun, Passage
from app.guardrails.access import refuse
from app.retrieval.hybrid import HybridRetriever, RetrievalResult
from app.tracing.recorder import current_recorder

if TYPE_CHECKING:
    from app.auth.principal import Principal


class PassageRecord(Record):
    id: uuid.UUID
    doc_id: str
    title: str
    version: str
    effective_date: date
    status: str
    section_path: str
    text: str
    quarantined: bool


class DocumentRecord(Record):
    """A document as a Principal may see it. Outside the allowed access levels only the ID, title
    and access level are given (plan §7: restricted ones show title only for an RM)."""

    doc_id: str
    title: str
    access_level: str
    viewable: bool = True
    type: str | None = None
    format: str | None = None
    version: str | None = None
    effective_date: date | None = None
    status: str | None = None
    owner_dept: str | None = None
    passage_count: int | None = None


class IngestionRunRecord(Record):
    id: uuid.UUID
    started_at: datetime
    finished_at: datetime | None
    added: int
    changed: int
    unchanged: int
    failed: int
    quarantined: int
    failures: list[dict[str, str | None]] = []  # source path and reason of each failed document (FR-083)


class KnowledgeAdapter(Adapter):
    store = "knowledge"

    def __init__(self, databases: Databases, settings: Settings) -> None:
        super().__init__(databases)
        self._retriever = HybridRetriever(self.engine, settings.embedding_model, top_k=settings.retrieval_top_k)

    async def retrieve(self, principal: Principal, query: str) -> RetrievalResult:
        """Hybrid search over what the Principal may see, recorded as a `retrieval` step: each
        passage with its scores, and what the filter excluded as counts only (FR-004, AS-5.1)."""
        recorder = current_recorder()
        if recorder is None:
            return await self._retriever.retrieve(query, AccessPolicy.allowed_access_levels(principal))
        with recorder.step("retrieval", "hybrid_search", input_summary=query) as step:
            result = await self._retriever.retrieve(query, AccessPolicy.allowed_access_levels(principal))
            step.output_summary = f"{len(result.passages)} passages"
            step.detail.update({
                "passages": [
                    {
                        "passage_id": str(p.passage_id), "doc_id": p.doc_id, "version": p.version,
                        "section_path": p.section_path, "score": round(p.score, 5), "cosine": round(p.cosine, 3),
                        "fts_rank": p.fts_rank, "vector_rank": p.vector_rank,
                    }
                    for p in result.passages
                ],
                "best_similarity": round(result.best_similarity, 3),
                "excluded": result.excluded,
            })
        return result

    async def passage(self, principal: Principal, passage_id: uuid.UUID) -> PassageRecord:
        """One passage, for a citation. A passage in a document the Principal may not see is refused
        and audited, exactly like one that doesn't exist."""
        async with self.session() as db:
            row = (
                await db.execute(
                    select(Passage, Document).join(Document, Document.id == Passage.document_id).where(Passage.id == passage_id)
                )
            ).first()
        if row is None or row.Document.access_level not in AccessPolicy.allowed_access_levels(principal):
            raise await refuse(self._databases, principal, f"passage:{passage_id}", "passage")
        p, d = row
        return PassageRecord(
            id=p.id, doc_id=d.doc_id, title=d.title, version=d.version, effective_date=d.effective_date,
            status=d.status, section_path=p.section_path, text=p.text, quarantined=p.quarantined,
        )

    async def documents(self, principal: Principal) -> list[DocumentRecord]:
        """Every document with its passage count; outside the allowed access levels, the ID,
        title and access level only (AS-6.2)."""
        allowed = AccessPolicy.allowed_access_levels(principal)
        counts = select(Passage.document_id, func.count().label("n")).group_by(Passage.document_id).subquery()
        async with self.session() as db:
            rows = await db.execute(
                select(Document, func.coalesce(counts.c.n, 0))
                .outerjoin(counts, counts.c.document_id == Document.id)
                .order_by(Document.doc_id, Document.version)
            )
            return [
                DocumentRecord.model_validate(d).model_copy(update={"passage_count": n})
                if d.access_level in allowed
                else DocumentRecord(doc_id=d.doc_id, title=d.title, access_level=d.access_level, viewable=False)
                for d, n in rows
            ]

    async def ingestion_runs(self, limit: int = 20) -> list[IngestionRunRecord]:
        """Newest first. Counts only, no content, so any signed-in user may see them (AS-6.3)."""
        async with self.session() as db:
            runs = list((await db.execute(select(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(limit))).scalars())
            failed = await db.execute(
                select(IngestionItem.run_id, IngestionItem.source_path, IngestionItem.reason)
                .where(IngestionItem.run_id.in_([r.id for r in runs]), IngestionItem.outcome == "failed")
                .order_by(IngestionItem.source_path)
            )
        failures: dict[uuid.UUID, list[dict[str, str | None]]] = {}
        for run_id, path, reason in failed:
            failures.setdefault(run_id, []).append({"source_path": path, "reason": reason})
        return [IngestionRunRecord.model_validate(r).model_copy(update={"failures": failures.get(r.id, [])}) for r in runs]
