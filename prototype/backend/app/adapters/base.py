"""What every adapter shares: its own store's engine only (NFR-005), and the Portfolio check that
runs before any query (FR-002), through the AccessGuard, which traces it and audits a refusal."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.db.engines import Databases
from app.guardrails.access import AccessGuard

if TYPE_CHECKING:
    from app.auth.principal import Principal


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
        """The Portfolio rule, before any query (AccessGuard). Returns the IDs as a list."""
        return await AccessGuard(self._databases).require_customers(principal, customer_ids, operation)
