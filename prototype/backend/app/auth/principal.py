"""The Principal (plan §5.1): who is asking, and which Customers they may reach. Built once per
request from the signed-in user; the Portfolio is resolved through the CRM adapter."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends

from app.adapters.crm import CrmAdapter
from app.auth.dependencies import AppDatabases, CurrentUser
from app.auth.sessions import SignedInUser
from app.db.engines import Databases


@dataclass(frozen=True)
class Principal:
    user_id: uuid.UUID
    username: str
    display_name: str
    role: str  # "rm" | "team_lead"
    team_id: uuid.UUID
    # The RMs whose Portfolios are in scope: the RM themself, or every RM in a Team Lead's team.
    rm_ids: frozenset[uuid.UUID]
    portfolio_customer_ids: frozenset[uuid.UUID]


async def resolve_principal(databases: Databases, user: SignedInUser) -> Principal:
    rm_ids, customer_ids = await CrmAdapter(databases).scope_of(user.id, user.role, user.team_id)
    return Principal(
        user_id=user.id,
        username=user.username,
        display_name=user.display_name,
        role=user.role,
        team_id=user.team_id,
        rm_ids=rm_ids,
        portfolio_customer_ids=customer_ids,
    )


async def current_principal(user: CurrentUser, databases: AppDatabases) -> Principal:
    return await resolve_principal(databases, user)


CurrentPrincipal = Annotated[Principal, Depends(current_principal)]
