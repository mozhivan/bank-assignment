"""Hybrid retrieval over Reference Document passages (FR-004, FR-022, FR-025, plan §5.4).

1. Filter first, in SQL: Effective Version, an access level the identity may see, not quarantined.
2. Full-text search (top 20) and vector search by cosine distance (top 20).
3. Fuse the two rankings with reciprocal rank fusion (k = 60) and keep the top 5.
4. Count what the filter excluded among the unfiltered candidates, by reason, without content.

The relevance threshold (FR-024) needs a score that means the same across queries, which fused
scores don't, so the result carries the best cosine similarity among the top 5 as well.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.retrieval.embedder import embed
from app.retrieval.rrf import K, reciprocal_rank_fusion

CANDIDATES = 20
EXCLUSION_REASONS = ("superseded", "restricted", "quarantined")

# websearch_to_tsquery joins the words with AND, so a full question would need every word in one
# passage. OR-ing them lets ts_rank_cd rank passages by how many of the words they cover.
# Ties are broken by document, version and position, never by the random passage UUID, so a
# re-ingestion can't reorder results.
_TSQUERY = "replace(websearch_to_tsquery('english', :q)::text, ' & ', ' | ')::tsquery"
_ALLOWED = "d.status = 'effective' AND d.access_level = ANY(:allowed) AND NOT p.quarantined"

_FTS_SQL = f"""
SELECT p.id FROM passages p JOIN documents d ON d.id = p.document_id
WHERE {{where}} AND p.tsv @@ {_TSQUERY}
ORDER BY ts_rank_cd(p.tsv, {_TSQUERY}) DESC, d.doc_id, d.version, p.seq
LIMIT :n
"""
_VECTOR_SQL = """
SELECT p.id FROM passages p JOIN documents d ON d.id = p.document_id
WHERE {where} AND p.embedding IS NOT NULL
ORDER BY p.embedding <=> CAST(CAST(:qv AS text) AS vector), d.doc_id, d.version, p.seq
LIMIT :n
"""
_DETAIL_SQL = """
SELECT p.id, d.doc_id, d.title, d.version, d.effective_date, p.section_path, p.text,
       1 - (p.embedding <=> CAST(CAST(:qv AS text) AS vector)) AS cosine
FROM passages p JOIN documents d ON d.id = p.document_id
WHERE p.id = ANY(:ids)
"""
_EXCLUDED_SQL = """
SELECT CASE WHEN d.status <> 'effective' THEN 'superseded'
            WHEN NOT (d.access_level = ANY(:allowed)) THEN 'restricted'
            ELSE 'quarantined' END AS reason,
       count(*) AS n
FROM passages p JOIN documents d ON d.id = p.document_id
WHERE p.id = ANY(:ids) AND NOT ({allowed})
GROUP BY 1
""".format(allowed=_ALLOWED)


@dataclass(frozen=True)
class RetrievedPassage:
    passage_id: uuid.UUID
    doc_id: str
    title: str
    version: str
    effective_date: date
    section_path: str
    text: str
    score: float  # fused (RRF)
    cosine: float
    fts_rank: int | None
    vector_rank: int | None


@dataclass(frozen=True)
class RetrievalResult:
    query: str
    passages: list[RetrievedPassage]
    best_similarity: float
    excluded: dict[str, int] = field(default_factory=dict)


def _vector_literal(vector: Iterable[float]) -> str:
    return "[" + ",".join(f"{x:.7f}" for x in vector) + "]"


class HybridRetriever:
    def __init__(self, engine: AsyncEngine, embedding_model: str, top_k: int = 5, candidates: int = CANDIDATES):
        self._engine = engine
        self._model = embedding_model
        self._top_k = top_k
        self._candidates = candidates

    async def retrieve(self, query: str, allowed_access_levels: Iterable[str]) -> RetrievalResult:
        allowed = sorted(set(allowed_access_levels))
        [vector] = await asyncio.to_thread(embed, [query], self._model)
        params = {"q": query, "qv": _vector_literal(vector), "allowed": allowed, "n": self._candidates}
        async with self._engine.connect() as conn:

            async def ids(sql: str, where: str) -> list[uuid.UUID]:
                return list((await conn.execute(text(sql.format(where=where)), params)).scalars())

            fts = await ids(_FTS_SQL, _ALLOWED)
            vec = await ids(_VECTOR_SQL, _ALLOWED)
            fused = reciprocal_rank_fusion([fts, vec], k=K)[: self._top_k]

            # The same two searches without the filter: what would have come up, and why it didn't.
            unfiltered = {*await ids(_FTS_SQL, "TRUE"), *await ids(_VECTOR_SQL, "TRUE")}
            excluded = {reason: 0 for reason in EXCLUSION_REASONS}
            for row in await conn.execute(text(_EXCLUDED_SQL), {**params, "ids": list(unfiltered)}):
                excluded[row.reason] = row.n

            details = {
                row.id: row
                for row in await conn.execute(text(_DETAIL_SQL), {**params, "ids": [i for i, _ in fused]})
            }

        passages = [
            RetrievedPassage(
                passage_id=pid, doc_id=details[pid].doc_id, title=details[pid].title, version=details[pid].version,
                effective_date=details[pid].effective_date, section_path=details[pid].section_path,
                text=details[pid].text, score=score, cosine=float(details[pid].cosine),
                fts_rank=fts.index(pid) + 1 if pid in fts else None,
                vector_rank=vec.index(pid) + 1 if pid in vec else None,
            )
            for pid, score in fused
        ]
        return RetrievalResult(
            query=query,
            passages=passages,
            best_similarity=max((p.cosine for p in passages), default=0.0),
            excluded=excluded,
        )
