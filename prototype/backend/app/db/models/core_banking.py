"""The `core_banking` store: accounts, transactions, Facilities, KYC Reviews (plan §6).

Customer IDs here are the same UUIDv5s as in `crm`, with no foreign key across databases.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.db.base import created_at, uuid_pk

AED = Numeric(18, 2)


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"
    id: Mapped[uuid.UUID] = uuid_pk()
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True)
    iban_masked: Mapped[str] = mapped_column(String(34))
    currency: Mapped[str] = mapped_column(String(3))
    kind: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = created_at()


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("direction IN ('credit', 'debit')", name="direction_valid"),
        Index("ix_transactions_account_booked", "account_id", "booked_on"),
    )
    id: Mapped[uuid.UUID] = uuid_pk()
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("accounts.id"))
    booked_on: Mapped[date] = mapped_column(Date)
    amount_aed: Mapped[Decimal] = mapped_column(AED)
    direction: Mapped[str] = mapped_column(String(6))
    counterparty: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = created_at()


class Facility(Base):
    __tablename__ = "facilities"
    id: Mapped[uuid.UUID] = uuid_pk()
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True)
    kind: Mapped[str] = mapped_column(String(64))
    limit_aed: Mapped[Decimal] = mapped_column(AED)
    utilised_aed: Mapped[Decimal] = mapped_column(AED)
    expires_on: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = created_at()


class KycReview(Base):
    __tablename__ = "kyc_reviews"
    id: Mapped[uuid.UUID] = uuid_pk()
    customer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True)
    last_reviewed_on: Mapped[date] = mapped_column(Date)
    next_due_on: Mapped[date] = mapped_column(Date)
    risk_rating: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = created_at()
