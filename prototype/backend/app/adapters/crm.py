"""CrmAdapter (plan §5.2): the only way into the `crm` store. Every read takes a Principal and
checks the Portfolio rule before it queries anything (FR-002, NFR-005). Its one write,
`commit_followup`, is called only by the Follow-up workflow's Commit step after the owning RM
approves (FR-042, FR-044); no agent tool can reach it."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.access.policy import AccessPolicy

from app.adapters.base import Adapter, Record
from app.db.models.crm import CallReport, Contact, Customer, FollowUpTask, NewsItem, OutboxEmail, RelationshipManager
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


class OutboxRecord(Record):
    id: uuid.UUID
    batch_id: uuid.UUID
    rm_id: uuid.UUID
    customer_id: uuid.UUID
    contact_id: uuid.UUID | None
    to_name: str | None
    to_email: str | None
    subject: str
    body: str
    approved_at: datetime


class FollowUpCommit(BaseModel):
    """An approved Follow-up batch, as `commit_followup` writes it."""

    batch_id: uuid.UUID
    owner_id: uuid.UUID
    customer_id: uuid.UUID
    meeting_date: date
    summary: str
    needs: list[Any]
    opportunities: list[Any]
    risks: list[Any]
    tasks: list[tuple[str, date]]  # (description, due date), each owned by the owner
    email_contact_id: uuid.UUID
    email_subject: str
    email_body: str
    approved_at: datetime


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

    async def commit_followup(self, principal: Principal, batch: FollowUpCommit) -> bool:
        """Write an approved batch: its Call Report, Tasks and outbox email in one transaction
        (FR-042). Only the owning RM may (FR-044). Keyed by `batch_id`, so committing the same
        batch again writes nothing and returns False (plan §5.7)."""
        if not AccessPolicy.can_decide_draft(principal, batch.owner_id):
            raise await refuse(self._databases, principal, f"batch:{batch.batch_id}", "commit_followup")
        await self.require_customers(principal, [batch.customer_id], "commit_followup")
        async with self.session() as db, db.begin():
            report_id = (
                await db.execute(
                    insert(CallReport)
                    .values(
                        customer_id=batch.customer_id, rm_id=batch.owner_id, meeting_date=batch.meeting_date,
                        summary=batch.summary, needs=batch.needs, opportunities=batch.opportunities, risks=batch.risks,
                        batch_id=batch.batch_id,
                    )
                    .on_conflict_do_nothing(index_elements=[CallReport.batch_id])
                    .returning(CallReport.id)
                )
            ).scalar_one_or_none()
            if report_id is None:
                return False  # this batch is already in the CRM
            if batch.tasks:
                await db.execute(insert(FollowUpTask).values([
                    {
                        "customer_id": batch.customer_id, "call_report_id": report_id, "owner_id": batch.owner_id,
                        "description": description, "due_date": due, "batch_id": batch.batch_id,
                    }
                    for description, due in batch.tasks
                ]))
            await db.execute(insert(OutboxEmail).values(
                rm_id=batch.owner_id, customer_id=batch.customer_id, contact_id=batch.email_contact_id,
                subject=batch.email_subject, body=batch.email_body, batch_id=batch.batch_id, approved_at=batch.approved_at,
            ))
        return True

    async def committed_batches(self, batch_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, datetime]:
        """Which of these batches are already in the CRM, with their approval time. For the
        startup reconciler, which acts for no user and reads only these keys."""
        ids = list(batch_ids)
        if not ids:
            return {}
        async with self.session() as db:
            rows = await db.execute(select(OutboxEmail.batch_id, OutboxEmail.approved_at).where(OutboxEmail.batch_id.in_(ids)))
            return {r.batch_id: r.approved_at for r in rows}

    async def outbox(self, principal: Principal, rm_ids: Iterable[uuid.UUID]) -> list[OutboxRecord]:
        """Approved emails of these RMs, newest first (FR-045). Nothing is ever sent."""
        wanted = list(rm_ids)
        for rm_id in wanted:
            if not AccessPolicy.can_see_records_of(principal, rm_id):
                raise await refuse(self._databases, principal, f"rm:{rm_id}", "outbox")
        async with self.session() as db:
            rows = await db.execute(
                select(OutboxEmail, Contact.name, Contact.email)
                .outerjoin(Contact, Contact.id == OutboxEmail.contact_id)
                .where(OutboxEmail.rm_id.in_(wanted))
                .order_by(OutboxEmail.approved_at.desc())
            )
            return [
                OutboxRecord(
                    id=e.id, batch_id=e.batch_id, rm_id=e.rm_id, customer_id=e.customer_id, contact_id=e.contact_id,
                    to_name=name, to_email=email, subject=e.subject, body=e.body, approved_at=e.approved_at,
                )
                for e, name, email in rows
            ]
