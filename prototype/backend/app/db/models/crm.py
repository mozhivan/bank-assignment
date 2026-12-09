"""The `crm` store: Customers, Contacts, Call Reports, Follow-up Tasks, the outbox (plan §6, §5.7)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.db.base import created_at, uuid_pk


class Base(DeclarativeBase):
    pass


class RelationshipManager(Base):
    """Mirrors `assistant.users` with role `rm`, so CRM ownership needs no cross-database join."""

    __tablename__ = "relationship_managers"
    id: Mapped[uuid.UUID] = uuid_pk()
    username: Mapped[str] = mapped_column(String(64), unique=True)
    display_name: Mapped[str] = mapped_column(String(200))
    team_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True))
    created_at: Mapped[datetime] = created_at()


class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[uuid.UUID] = uuid_pk()
    code: Mapped[str] = mapped_column(String(32), unique=True)
    trade_name: Mapped[str] = mapped_column(String(200))
    legal_form: Mapped[str] = mapped_column(String(64))
    emirate: Mapped[str] = mapped_column(String(64))
    sector: Mapped[str] = mapped_column(String(100))
    turnover_band: Mapped[str] = mapped_column(String(32))
    risk_rating: Mapped[str] = mapped_column(String(16))
    rm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("relationship_managers.id"), index=True)
    created_at: Mapped[datetime] = created_at()


class Contact(Base):
    __tablename__ = "contacts"
    id: Mapped[uuid.UUID] = uuid_pk()
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(320))
    phone: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = created_at()


class CallReport(Base):
    """`batch_id` is unique: committing the same approved batch twice writes nothing (FR-042)."""

    __tablename__ = "call_reports"
    id: Mapped[uuid.UUID] = uuid_pk()
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"), index=True)
    rm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("relationship_managers.id"))
    meeting_date: Mapped[date] = mapped_column(Date)
    summary: Mapped[str] = mapped_column(Text)
    needs: Mapped[list[Any]] = mapped_column(JSONB, server_default="[]")
    opportunities: Mapped[list[Any]] = mapped_column(JSONB, server_default="[]")
    risks: Mapped[list[Any]] = mapped_column(JSONB, server_default="[]")
    batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), unique=True)
    created_at: Mapped[datetime] = created_at()


class FollowUpTask(Base):
    __tablename__ = "follow_up_tasks"
    __table_args__ = (CheckConstraint("status IN ('open', 'done')", name="status_valid"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"), index=True)
    call_report_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("call_reports.id"))
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("relationship_managers.id"))
    description: Mapped[str] = mapped_column(Text)
    due_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(16), server_default="open")
    batch_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), index=True)
    created_at: Mapped[datetime] = created_at()


class OutboxEmail(Base):
    """Approved emails to Contacts. Nothing is ever sent (FR-045)."""

    __tablename__ = "outbox_emails"
    id: Mapped[uuid.UUID] = uuid_pk()
    rm_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("relationship_managers.id"), index=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"))
    contact_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("contacts.id"))
    subject: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text)
    batch_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), unique=True)
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at()


class NewsItem(Base):
    __tablename__ = "news_items"
    __table_args__ = (CheckConstraint("tone IN ('positive', 'neutral', 'negative')", name="tone_valid"),)
    id: Mapped[uuid.UUID] = uuid_pk()
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customers.id"), index=True)
    published_on: Mapped[date] = mapped_column(Date)
    headline: Mapped[str] = mapped_column(String(300))
    tone: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = created_at()

