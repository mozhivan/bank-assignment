"""CrmAdapter (plan §5.2): the only way into the `crm` store. Every read takes a Principal and
checks the Portfolio rule before it queries anything (FR-002, NFR-005). The follow-up commit
(`commit_followup`) arrives with T-044."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from datetime import date
from typing import TYPE_CHECKING, Any

from sqlalchemy import select

from app.adapters.base import Adapter, Record
from app.db.models.crm import CallReport, Contact, Customer, FollowUpTask, NewsItem, RelationshipManager
from app.guardrails.access import refuse

if TYPE_CHECKING:
    from app.auth.principal import Principal


class CustomerSummary(Record):
    id: uuid.UUID
    code: str
    trade_name: str
    legal_form: str
    emirate: str
    sector: str
    turnover_band: str
    risk_rating: str
    rm_id: uuid.UUID


class ContactRecord(Record):
    id: uuid.UUID
    name: str
    role: str
    email: str | None
    phone: str | None


class CustomerProfile(CustomerSummary):
    contacts: list[ContactRecord]


class CallReportRecord(Record):
    id: uuid.UUID
    customer_id: uuid.UUID
    rm_id: uuid.UUID
    meeting_date: date
    summary: str
    needs: list[Any]
    opportunities: list[Any]
    risks: list[Any]


class TaskRecord(Record):
    id: uuid.UUID
    customer_id: uuid.UUID
    owner_id: uuid.UUID
    description: str
    due_date: date
    status: str


class NewsRecord(Record):
    id: uuid.UUID
    customer_id: uuid.UUID
    published_on: date
    headline: str
    tone: str


class CrmAdapter(Adapter):
    store = "crm"

    async def scope_of(
        self, user_id: uuid.UUID, role: str, team_id: uuid.UUID
    ) -> tuple[frozenset[uuid.UUID], frozenset[uuid.UUID]]:
        """The RMs and Customers a signed-in user may reach. This is what builds the Principal, so
        it is the one read that takes none."""
        async with self.session() as db:
            if role == "team_lead":
                rm_ids = frozenset(
                    (await db.execute(select(RelationshipManager.id).where(RelationshipManager.team_id == team_id))).scalars()
                )
            else:
                rm_ids = frozenset({user_id})
            customers = (await db.execute(select(Customer.id).where(Customer.rm_id.in_(rm_ids)))).scalars()
            return rm_ids, frozenset(customers)

    async def portfolio(self, principal: Principal, rm_id: uuid.UUID | None = None) -> list[CustomerSummary]:
        """The Customers in scope, by code; a Team Lead may narrow it to one RM of the team (AS-1.4)."""
        if rm_id is not None and rm_id not in principal.rm_ids:
            raise await refuse(self._databases, principal, f"rm:{rm_id}", "portfolio")
        rm_ids = principal.rm_ids if rm_id is None else {rm_id}
        ids = await self.require_customers(principal, principal.portfolio_customer_ids, "portfolio")
        async with self.session() as db:
            rows = await db.execute(
                select(Customer).where(Customer.id.in_(ids), Customer.rm_id.in_(rm_ids)).order_by(Customer.code)
            )
            return [CustomerSummary.model_validate(c) for c in rows.scalars()]

    async def customer(self, principal: Principal, customer_id: uuid.UUID) -> CustomerProfile:
        await self.require_customers(principal, [customer_id], "customer")
        async with self.session() as db:
            customer = await db.get_one(Customer, customer_id)
            contacts = (
                await db.execute(select(Contact).where(Contact.customer_id == customer_id).order_by(Contact.name))
            ).scalars()
            return CustomerProfile(
                **CustomerSummary.model_validate(customer).model_dump(),
                contacts=[ContactRecord.model_validate(c) for c in contacts],
            )

    async def contacts(self, principal: Principal, customer_id: uuid.UUID) -> list[ContactRecord]:
        await self.require_customers(principal, [customer_id], "contacts")
        async with self.session() as db:
            rows = await db.execute(select(Contact).where(Contact.customer_id == customer_id).order_by(Contact.name))
            return [ContactRecord.model_validate(c) for c in rows.scalars()]

    async def call_reports(self, principal: Principal, customer_id: uuid.UUID) -> list[CallReportRecord]:
        """Newest first."""
        await self.require_customers(principal, [customer_id], "call_reports")
        async with self.session() as db:
            rows = await db.execute(
                select(CallReport).where(CallReport.customer_id == customer_id).order_by(CallReport.meeting_date.desc())
            )
            return [CallReportRecord.model_validate(r) for r in rows.scalars()]

    async def open_tasks(self, principal: Principal, customer_id: uuid.UUID) -> list[TaskRecord]:
        await self.require_customers(principal, [customer_id], "open_tasks")
        async with self.session() as db:
            rows = await db.execute(
                select(FollowUpTask)
                .where(FollowUpTask.customer_id == customer_id, FollowUpTask.status == "open")
                .order_by(FollowUpTask.due_date)
            )
            return [TaskRecord.model_validate(t) for t in rows.scalars()]

    async def news(self, principal: Principal, customer_ids: Iterable[uuid.UUID]) -> list[NewsRecord]:
        """Newest first."""
        ids = await self.require_customers(principal, customer_ids, "news")
        async with self.session() as db:
            rows = await db.execute(
                select(NewsItem).where(NewsItem.customer_id.in_(ids)).order_by(NewsItem.published_on.desc(), NewsItem.id)
            )
            return [NewsRecord.model_validate(n) for n in rows.scalars()]
