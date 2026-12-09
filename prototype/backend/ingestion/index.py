"""Stage 7: write a document and its passages (FR-081). One transaction per document, so a
failure leaves nothing half-written. Re-ingesting a changed version replaces its passages; a
newer version of the same document ID marks the older ones Superseded."""

from __future__ import annotations

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncConnection

from app.db.models.knowledge import Document, Passage
from ingestion.discover import SourceFile
from ingestion.metadata import DocMeta
from ingestion.scan import ScannedChunk


async def is_unchanged(conn: AsyncConnection, source: SourceFile) -> bool:
    found = await conn.scalar(select(func.count()).select_from(Document).where(Document.content_hash == source.sha256))
    return bool(found)


async def index_document(
    conn: AsyncConnection, source: SourceFile, meta: DocMeta, chunks: list[ScannedChunk], vectors: list[list[float]]
) -> str:
    """Insert or replace one document version. Returns 'added' or 'changed'."""
    values = {
        "doc_id": meta.doc_id, "title": meta.title, "type": meta.type, "format": source.format,
        "version": meta.version, "effective_date": meta.effective_date, "status": meta.status,
        "owner_dept": meta.owner_dept, "access_level": meta.access_level,
        "content_hash": source.sha256, "source_path": source.name,
    }
    existing = await conn.scalar(
        select(Document.id).where(Document.doc_id == meta.doc_id, Document.version == meta.version)
    )
    if existing:
        await conn.execute(update(Document).where(Document.id == existing).values(**values))
        await conn.execute(delete(Passage).where(Passage.document_id == existing))
        document_id, outcome = existing, "changed"
    else:
        document_id = await conn.scalar(Document.__table__.insert().values(**values).returning(Document.id))
        outcome = "added"
    await conn.execute(
        Passage.__table__.insert(),
        [
            {
                "document_id": document_id, "seq": seq, "section_path": c.chunk.section_path, "text": c.chunk.text,
                "tokens": c.chunk.tokens, "embedding": vector, "quarantined": c.quarantine_reason is not None,
                "quarantine_reason": c.quarantine_reason,
            }
            for seq, (c, vector) in enumerate(zip(chunks, vectors, strict=True), start=1)
        ],
    )
    return outcome


async def supersede_older_versions(conn: AsyncConnection) -> int:
    """Within each document ID, every version but the newest becomes Superseded (FR-081)."""
    rows = (await conn.execute(select(Document.id, Document.doc_id, Document.version, Document.status))).all()
    newest: dict[str, tuple[tuple[int, ...], object]] = {}
    for row in rows:
        key = DocMeta.parse_version(row.version)
        if row.doc_id not in newest or key > newest[row.doc_id][0]:
            newest[row.doc_id] = (key, row.id)
    stale = [r.id for r in rows if r.id != newest[r.doc_id][1] and r.status != "superseded"]
    if stale:
        await conn.execute(update(Document).where(Document.id.in_(stale)).values(status="superseded"))
    return len(stale)
