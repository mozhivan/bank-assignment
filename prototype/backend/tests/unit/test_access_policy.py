"""AccessPolicy (plan §5.1): the Portfolio rule, Restricted Documents and who may decide a Draft."""

from __future__ import annotations

import uuid

from app.access.policy import AccessPolicy
from app.auth.principal import Principal

TEAM = uuid.uuid4()
A_CUSTOMER, B_CUSTOMER = uuid.uuid4(), uuid.uuid4()


def principal(role: str, customers: set[uuid.UUID]) -> Principal:
    return Principal(
        user_id=uuid.uuid4(), username=f"{role}.x", display_name=role, role=role, team_id=TEAM,
        rm_ids=frozenset(), portfolio_customer_ids=frozenset(customers),
    )


RM_A = principal("rm", {A_CUSTOMER})
RM_B = principal("rm", {B_CUSTOMER})
LEAD = principal("team_lead", {A_CUSTOMER, B_CUSTOMER})


def test_FR_002_an_rm_sees_their_portfolio_and_a_team_lead_the_team_union():
    assert AccessPolicy.can_see_customer(RM_A, A_CUSTOMER)
    assert not AccessPolicy.can_see_customer(RM_A, B_CUSTOMER)
    assert not AccessPolicy.can_see_customer(RM_A, uuid.uuid4())
    assert AccessPolicy.can_see_customer(LEAD, A_CUSTOMER) and AccessPolicy.can_see_customer(LEAD, B_CUSTOMER)


def test_FR_004_only_a_team_lead_may_search_restricted_documents():
    assert AccessPolicy.allowed_access_levels(RM_A) == frozenset({"standard"})
    assert AccessPolicy.allowed_access_levels(LEAD) == frozenset({"standard", "restricted"})


def test_FR_005_only_the_owning_rm_may_decide_a_draft():
    assert AccessPolicy.can_decide_draft(RM_A, owner_id=RM_A.user_id)
    assert not AccessPolicy.can_decide_draft(RM_B, owner_id=RM_A.user_id)
    # A Team Lead sees the team's Drafts but never decides them (spec decision 1, AS-4.8).
    lead_owned = principal("team_lead", set())
    assert not AccessPolicy.can_decide_draft(LEAD, owner_id=RM_A.user_id)
    assert not AccessPolicy.can_decide_draft(lead_owned, owner_id=lead_owned.user_id)
