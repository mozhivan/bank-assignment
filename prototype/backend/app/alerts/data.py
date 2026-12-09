"""Loading what the rules read, through the adapters only (plan §5.3, NFR-005): one batch per
source for a whole Portfolio, every read checked against the Principal (FR-002)."""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Iterable
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from app.adapters.core_banking import CoreBankingAdapter
from app.adapters.crm import CrmAdapter
from app.alerts.model import CustomerData
from app.alerts.rules import Rules
from app.db.engines import Databases

if TYPE_CHECKING:
    from app.auth.principal import Principal


def _by_customer(records: Iterable[BaseModel]) -> dict[uuid.UUID, list[dict[str, Any]]]:
    grouped: dict[uuid.UUID, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        row = record.model_dump()
        grouped[row["customer_id"]].append(row)
    return grouped


async def load_portfolio_data(
    databases: Databases, principal: Principal, as_of: date, rules: Rules, rm_id: uuid.UUID | None = None
) -> list[CustomerData]:
    """Every Customer in the Principal's Portfolio (or one RM's, for a Team Lead), with its
    Facilities, KYC Reviews, payments in the rules' window and news."""
    crm, core = CrmAdapter(databases), CoreBankingAdapter(databases)
    customers = await crm.portfolio(principal, rm_id)
    ids = [c.id for c in customers]
    if not ids:
        return []
    window = rules.unusual_payment.recent_days + rules.unusual_payment.baseline_days
    facilities = _by_customer(await core.facilities(principal, ids))
    kyc = _by_customer(await core.kyc_reviews(principal, ids))
    payments = _by_customer(await core.payments(principal, ids, since=as_of - timedelta(days=window)))
    news = _by_customer(await crm.news(principal, ids))
    return [
        CustomerData(
            customer_id=c.id, code=c.code, trade_name=c.trade_name,
            facilities=facilities[c.id], kyc_reviews=kyc[c.id], payments=payments[c.id], news=news[c.id],
        )
        for c in customers
    ]
