"""The `knowledge` store: Reference Documents, passages, ingestion runs (plan §6, §5.10)."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Computed,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.db.base import created_at, uuid_pk

EMBEDDING_DIMENSIONS = 384  # paraphrase-multilingual-MiniLM-L12-v2 (plan §2)


class Base(DeclarativeBase):
    pass


class Document(Base):
    """One version of a Reference Document. Only the Effective Version answers (FR-022)."""

    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("doc_id", "version", name="uq_documents_doc_version"),
        CheckConstraint("status IN ('effective', 'superseded')", name="status_valid"),
        CheckConstraint("access_level IN ('standard', 'restricted')", name="access_level_valid"),
        CheckConstraint("format IN ('pdf', 'docx', 'md')", name="format_valid"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    doc_id: Mapped[str] = mapped_column(String(16), index=True)  # RD-01 … RD-12
    title: Mapped[str] = mapped_column(String(300))
    type: Mapped[str] = mapped_column(String(32))
    format: Mapped[str] = mapped_column(String(8))
    version: Mapped[str] = mapped_column(String(16))
    effective_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(16))
    owner_dept: Mapped[str] = mapped_column(String(100))
    access_level: Mapped[str] = mapped_column(String(16))
    content_hash: Mapped[str] = mapped_column(String(64))
    source_path: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = created_at()


class Passage(Base):
    __tablename__ = "passages"
    __table_args__ = (
        UniqueConstraint("document_id", "seq", name="uq_passages_document_seq"),
        Index("ix_passages_tsv", "tsv", postgresql_using="gin"),
        # Cosine distance (`<=>`), as the retriever queries it (plan §5.4).
        Index(
            "ix_passages_embedding", "embedding", postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    seq: Mapped[int] = mapped_column(Integer)
    section_path: Mapped[str] = mapped_column(String(300))
    text: Mapped[str] = mapped_column(Text)
    tokens: Mapped[int] = mapped_column(Integer)
    # Full-text search over the section heading and the text. The documents are in English.
    tsv: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed("to_tsvector('english', coalesce(section_path, '') || ' ' || text)", persisted=True),
    )
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIMENSIONS))
    quarantined: Mapped[bool] = mapped_column(Boolean, server_default="false")
    quarantine_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at()


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"
    id: Mapped[uuid.UUID] = uuid_pk()
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    added: Mapped[int] = mapped_column(Integer, server_default="0")
    changed: Mapped[int] = mapped_column(Integer, server_default="0")
    unchanged: Mapped[int] = mapped_column(Integer, server_default="0")
    failed: Mapped[int] = mapped_column(Integer, server_default="0")
    quarantined: Mapped[int] = mapped_column(Integer, server_default="0")
    created_at: Mapped[datetime] = created_at()


class IngestionItem(Base):
    __tablename__ = "ingestion_items"
    __table_args__ = (
        CheckConstraint(
            "outcome IN ('added', 'changed', 'unchanged', 'failed', 'quarantined')", name="outcome_valid"
        ),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ingestion_runs.id", ondelete="CASCADE"), index=True)
    source_path: Mapped[str] = mapped_column(String(300))
    outcome: Mapped[str] = mapped_column(String(16))
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at()
