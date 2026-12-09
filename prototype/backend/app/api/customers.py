"""The Portfolio and Customer profiles (plan §7; AS-1.2, AS-1.3). Everything goes through the CRM
adapter, which checks the Portfolio rule first."""

from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.adapters.crm import CrmAdapter, CustomerProfile, CustomerSummary
from app.auth.dependencies import AppDatabases
from app.auth.principal import CurrentPrincipal

router = APIRouter(tags=["customers"])


@router.get("/customers", response_model=list[CustomerSummary])
async def list_customers(principal: CurrentPrincipal, databases: AppDatabases, rm_id: uuid.UUID | None = None):
    """The Portfolio in scope; `rm_id` narrows a Team Lead's view to one RM of the team."""
    return await CrmAdapter(databases).portfolio(principal, rm_id)


@router.get("/customers/{customer_id}", response_model=CustomerProfile)
async def get_customer(customer_id: uuid.UUID, principal: CurrentPrincipal, databases: AppDatabases):
    return await CrmAdapter(databases).customer(principal, customer_id)
