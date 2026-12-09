"""CoreBankingAdapter (plan §5.2): read-only access to the `core_banking` store. Every read takes
a Principal and checks the Portfolio rule before it queries anything (FR-002, NFR-005)."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import select

from app.adapters.base import Adapter, Record
from app.db.models.core_banking import Account, Facility, KycReview, Transaction

if TYPE_CHECKING:
    from app.auth.principal import Principal

OVERDRAFT = "overdraft"


class FacilityRecord(Record):
    id: uuid.UUID
    customer_id: uuid.UUID
    kind: str
    limit_aed: Decimal
    utilised_aed: Decimal
    expires_on: date


class PaymentRecord(Record):
    id: uuid.UUID
    customer_id: uuid.UUID
    booked_on: date
    amount_aed: Decimal
    direction: str
    counterparty: str


class KycReviewRecord(Record):
    id: uuid.UUID
    customer_id: uuid.UUID
    last_reviewed_on: date
    next_due_on: date
    risk_rating: str


class CoreBankingAdapter(Adapter):
    store = "core_banking"

    async def facilities(self, principal: Principal, customer_ids: Iterable[uuid.UUID]) -> list[FacilityRecord]:
        ids = await self.require_customers(principal, customer_ids, "facilities")
        return await self._facilities(ids)

    async def overdraft_positions(self, principal: Principal, customer_ids: Iterable[uuid.UUID]) -> list[FacilityRecord]:
        """Each Customer's overdraft Facility: its limit and what is drawn today (spec §6.1)."""
        ids = await self.require_customers(principal, customer_ids, "overdraft_positions")
        return await self._facilities(ids, kind=OVERDRAFT)

    async def payments(
        self, principal: Principal, customer_ids: Iterable[uuid.UUID], since: date
    ) -> list[PaymentRecord]:
        """Transactions booked on or after `since`, oldest first."""
        ids = await self.require_customers(principal, customer_ids, "payments")
        async with self.session() as db:
            rows = await db.execute(
                select(Transaction, Account.customer_id)
                .join(Account, Account.id == Transaction.account_id)
                .where(Account.customer_id.in_(ids), Transaction.booked_on >= since)
                .order_by(Transaction.booked_on, Transaction.id)
            )
            return [
                PaymentRecord(
                    id=t.id, customer_id=customer_id, booked_on=t.booked_on, amount_aed=t.amount_aed,
                    direction=t.direction, counterparty=t.counterparty,
                )
                for t, customer_id in rows
            ]

    async def kyc_reviews(self, principal: Principal, customer_ids: Iterable[uuid.UUID]) -> list[KycReviewRecord]:
        ids = await self.require_customers(principal, customer_ids, "kyc_reviews")
        async with self.session() as db:
            rows = await db.execute(select(KycReview).where(KycReview.customer_id.in_(ids)).order_by(KycReview.next_due_on))
            return [KycReviewRecord.model_validate(k) for k in rows.scalars()]

    async def _facilities(self, ids: list[uuid.UUID], kind: str | None = None) -> list[FacilityRecord]:
        query = select(Facility).where(Facility.customer_id.in_(ids))
        if kind is not None:
            query = query.where(Facility.kind == kind)
        async with self.session() as db:
            rows = await db.execute(query.order_by(Facility.customer_id, Facility.kind, Facility.id))
            return [FacilityRecord.model_validate(f) for f in rows.scalars()]
