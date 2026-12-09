"""AccessGuard (FR-055, FR-002, FR-003): the Portfolio rule on every adapter call and tool call.
It runs before any query, records a pass or fail step in the current trace, and audits a refusal
before raising AccessDenied (answered as 403 with no data)."""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from typing import TYPE_CHECKING

from app.access.policy import AccessDenied, AccessPolicy
from app.audit.writer import record_audit
from app.db.engines import Databases
from app.guardrails.result import GuardResult
from app.guardrails.trace import record_guard

if TYPE_CHECKING:
    from app.auth.principal import Principal


async def refuse(databases: Databases, principal: Principal, target: str, operation: str) -> AccessDenied:
    """Audit a refusal and return the exception for the caller to raise. `target` names what was
    asked for, such as `customer:<id>`; nothing about it is returned."""
    await record_audit(
        databases,
        action="access_denied",
        outcome="refused",
        user_id=principal.user_id,
        target=target,
        detail={"operation": operation, "role": principal.role},
    )
    return AccessDenied(target)


class AccessGuard:
    name = "access_guard"

    def __init__(self, databases: Databases) -> None:
        self._databases = databases

    async def require_customers(
        self, principal: Principal, customer_ids: Iterable[uuid.UUID], operation: str
    ) -> list[uuid.UUID]:
        """The IDs as a list, once all are in scope; otherwise the first one out of scope is refused."""
        ids = list(customer_ids)
        denied = next((c for c in ids if not AccessPolicy.can_see_customer(principal, c)), None)
        detail = {"operation": operation, "customers": len(ids)}
        if denied is None:
            record_guard(GuardResult(self.name, passed=True, detail=detail))
            return ids
        record_guard(GuardResult(self.name, passed=False, blocked=True, detail={**detail, "refused": f"customer:{denied}"}))
        raise await refuse(self._databases, principal, f"customer:{denied}", operation)
