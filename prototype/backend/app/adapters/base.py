"""What every adapter shares: its own store's engine only (NFR-005), and the Portfolio check that
runs before any query (FR-002), auditing each refusal (FR-003)."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.access.policy import AccessDenied, AccessPolicy
from app.audit.writer import record_audit
from app.db.engines import Databases

if TYPE_CHECKING:
    from app.auth.principal import Principal


async def refuse(databases: Databases, principal: Principal, target: str, operation: str) -> AccessDenied:
    """Audit a refusal and return the exception for the caller to raise."""
    await record_audit(
        databases,
        action="access_denied",
        outcome="refused",
        user_id=principal.user_id,
        target=target,
        detail={"operation": operation, "role": principal.role},
    )
    return AccessDenied(target)


class Record(BaseModel):
    """What an adapter returns: plain, immutable values, never ORM rows."""

    model_config = ConfigDict(from_attributes=True, frozen=True)


class Adapter:
    store: str  # the one database this adapter reads

    def __init__(self, databases: Databases) -> None:
        self._databases = databases

    @property
    def engine(self) -> AsyncEngine:
        return self._databases.engines[self.store]

    def session(self) -> AsyncSession:
        return self._databases.session_factories[self.store]()

    async def require_customers(self, principal: Principal, customer_ids: Iterable[uuid.UUID], operation: str) -> list[uuid.UUID]:
        """The Portfolio rule, before any query: refuses (and audits) the first Customer out of
        scope. Returns the IDs as a list for the query."""
        ids = list(customer_ids)
        for customer_id in ids:
            if not AccessPolicy.can_see_customer(principal, customer_id):
                raise await refuse(self._databases, principal, f"customer:{customer_id}", operation)
        return ids
