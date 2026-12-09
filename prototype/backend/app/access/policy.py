"""AccessPolicy (plan §5.1): the three access rules, as pure functions of a Principal.

Callers enforce them: every adapter read checks the Portfolio rule before it queries anything
(FR-002, NFR-005), and a refusal raises AccessDenied, which is audited and answered with 403 and
no data (FR-003).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.auth.principal import Principal

STANDARD, RESTRICTED = "standard", "restricted"


class AccessDenied(Exception):
    """A Principal asked for something outside its scope. `target` names it for the audit log,
    such as `customer:<id>`; nothing about the target itself is carried."""

    def __init__(self, target: str) -> None:
        super().__init__(f"access denied: {target}")
        self.target = target


class AccessPolicy:
    @staticmethod
    def can_see_customer(principal: Principal, customer_id: uuid.UUID) -> bool:
        """An RM sees their own Portfolio; a Team Lead the union of the team's Portfolios. Both are
        resolved into `portfolio_customer_ids` when the Principal is built."""
        return customer_id in principal.portfolio_customer_ids

    @staticmethod
    def allowed_access_levels(principal: Principal) -> frozenset[str]:
        """Restricted Documents are for Team Leads only (FR-004)."""
        return frozenset({STANDARD, RESTRICTED}) if principal.role == "team_lead" else frozenset({STANDARD})

    @staticmethod
    def can_see_records_of(principal: Principal, owner_id: uuid.UUID | None) -> bool:
        """Traces and Drafts: an RM sees their own; a Team Lead also those of the team's RMs."""
        if owner_id is None:
            return False
        return owner_id == principal.user_id or (principal.role == "team_lead" and owner_id in principal.rm_ids)

    @staticmethod
    def owners_in_view(principal: Principal, rm_id: uuid.UUID | None = None) -> list[uuid.UUID]:
        """Whose Drafts or outbox a list shows: the one RM asked for, else an RM's own, else
        the Team Lead's whole team. Whether `rm_id` may be seen is checked where it is read."""
        if rm_id is not None:
            return [rm_id]
        return [principal.user_id] if principal.role == "rm" else sorted(principal.rm_ids)

    @staticmethod
    def can_decide_draft(principal: Principal, owner_id: uuid.UUID) -> bool:
        """Only the RM who owns a Draft approves or rejects it (FR-005); a Team Lead only views."""
        return principal.role == "rm" and principal.user_id == owner_id
