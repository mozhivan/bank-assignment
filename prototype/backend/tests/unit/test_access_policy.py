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


def test_FR_060_traces_and_drafts_are_shown_to_their_owner_and_the_owners_team_lead():
    lead = Principal(
        user_id=uuid.uuid4(), username="tl.x", display_name="tl", role="team_lead", team_id=TEAM,
        rm_ids=frozenset({RM_A.user_id}), portfolio_customer_ids=frozenset(),
    )
    assert AccessPolicy.can_see_records_of(RM_A, RM_A.user_id)
    assert not AccessPolicy.can_see_records_of(RM_B, RM_A.user_id)
    assert AccessPolicy.can_see_records_of(lead, RM_A.user_id) and AccessPolicy.can_see_records_of(lead, lead.user_id)
    assert not AccessPolicy.can_see_records_of(lead, RM_B.user_id)  # not in this lead's team
    assert not AccessPolicy.can_see_records_of(RM_A, None)
