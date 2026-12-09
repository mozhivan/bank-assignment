"""US-1 Portfolio access (T-031): AS-1.2, AS-1.3, FR-002, FR-003, NFR-005. FR-005 is a unit test
of the policy (tests/unit/test_access_policy.py).

Expected Portfolios come from the seeded data set itself, not from the code under test.
"""

from __future__ import annotations

import uuid

import pytest

from app.access.policy import AccessDenied
from app.adapters.core_banking import CoreBankingAdapter
from app.adapters.crm import CrmAdapter
from app.adapters.knowledge import KnowledgeAdapter
from app.auth.principal import resolve_principal
from app.auth.sessions import SignedInUser
from ingestion.runs import ingest
from seed.identities import RM_A, RM_B, TEAM_LEAD, Identity
from seed.ids import uuid_for
from tests.db import audit_events, fetch


def rm_id(identity: Identity) -> uuid.UUID:
    return uuid_for("user", identity.username)


def portfolio(dataset, identity: Identity) -> set[str]:
    return {str(c["id"]) for c in dataset.crm["customers"] if c["rm_id"] == rm_id(identity)}


async def principal_of(app, dataset, identity: Identity):
    [user] = [u for u in dataset.assistant["users"] if u["username"] == identity.username]
    signed_in = SignedInUser(user["id"], user["username"], user["display_name"], user["role"], user["team_id"], "-")
    return await resolve_principal(app.state.databases, signed_in)


async def test_AS_1_2_an_rm_sees_only_their_own_portfolio(client_as_rm_a, seeded):
    response = await client_as_rm_a.get("/api/customers")

    assert response.status_code == 200
    customers = response.json()
    assert {c["id"] for c in customers} == portfolio(seeded, RM_A)
    assert len(customers) >= 10
    assert {c["rm_id"] for c in customers} == {str(rm_id(RM_A))}


async def test_AS_1_3_FR_002_FR_003_rm_a_is_refused_every_rm_b_customer_through_the_api(
    client_as_rm_a, seeded, settings
):
    targets = sorted(portfolio(seeded, RM_B)) + [str(uuid.uuid4())]  # an ID that doesn't exist answers the same

    for customer_id in targets:
        response = await client_as_rm_a.get(f"/api/customers/{customer_id}")
        assert response.status_code == 403
        assert set(response.json()) == {"error"}  # no data about the Customer
        assert response.json()["error"]["code"] == "forbidden"

    switched = await client_as_rm_a.get("/api/customers", params={"rm_id": str(rm_id(RM_B))})
    assert switched.status_code == 403

    refusals = await audit_events(settings, "access_denied")
    assert [e["target"] for e in refusals[: len(targets)]] == [f"customer:{c}" for c in targets]
    assert all(e["outcome"] == "refused" and e["user_id"] == rm_id(RM_A) for e in refusals)
    assert all(len(e["trace_id"]) == 32 for e in refusals)
    assert len(refusals) == len(targets) + 1


async def test_AS_1_3_FR_002_FR_003_rm_a_is_refused_rm_b_customers_through_adapter_calls(app, seeded, settings):
    rm_a = await principal_of(app, seeded, RM_A)
    other = uuid.UUID(sorted(portfolio(seeded, RM_B))[0])
    crm, core = CrmAdapter(app.state.databases), CoreBankingAdapter(app.state.databases)
    calls = [
        crm.customer(rm_a, other),
        crm.contacts(rm_a, other),
        crm.call_reports(rm_a, other),
        crm.open_tasks(rm_a, other),
        crm.news(rm_a, [other]),
        core.facilities(rm_a, [other]),
        core.overdraft_positions(rm_a, [other]),
        core.payments(rm_a, [other], since=seeded.seed_day.replace(month=1)),
        core.kyc_reviews(rm_a, [other]),
    ]

    for call in calls:
        with pytest.raises(AccessDenied):
            await call

    refusals = await audit_events(settings, "access_denied")
    assert len(refusals) == len(calls)
    assert {e["target"] for e in refusals} == {f"customer:{other}"}


async def test_AS_1_3_an_rm_reads_their_own_customer_with_contacts(client_as_rm_a, seeded, settings):
    own = sorted(portfolio(seeded, RM_A))[0]
    expected_contacts = {c["name"] for c in seeded.crm["contacts"] if str(c["customer_id"]) == own}

    response = await client_as_rm_a.get(f"/api/customers/{own}")

    assert response.status_code == 200
    assert response.json()["id"] == own
    assert {c["name"] for c in response.json()["contacts"]} == expected_contacts
    assert await audit_events(settings, "access_denied") == []


async def test_AS_1_2_a_team_lead_sees_both_portfolios_and_can_pick_one_rm(client_as_team_lead, seeded):
    everyone = portfolio(seeded, RM_A) | portfolio(seeded, RM_B)

    listed = (await client_as_team_lead.get("/api/customers")).json()
    assert {c["id"] for c in listed} == everyone

    only_b = (await client_as_team_lead.get("/api/customers", params={"rm_id": str(rm_id(RM_B))})).json()
    assert {c["id"] for c in only_b} == portfolio(seeded, RM_B)

    for customer_id in (sorted(portfolio(seeded, RM_A))[0], sorted(portfolio(seeded, RM_B))[0]):
        assert (await client_as_team_lead.get(f"/api/customers/{customer_id}")).status_code == 200


async def test_FR_002_adapters_return_data_only_for_customers_in_scope(app, seeded):
    rm_a, lead = await principal_of(app, seeded, RM_A), await principal_of(app, seeded, TEAM_LEAD)
    own = [uuid.UUID(c) for c in sorted(portfolio(seeded, RM_A))]
    core = CoreBankingAdapter(app.state.databases)

    positions = await core.overdraft_positions(rm_a, own)
    assert {p.customer_id for p in positions} == set(own)  # every seeded Customer has an overdraft
    assert all(p.kind == "overdraft" for p in positions)
    assert {k.customer_id for k in await core.kyc_reviews(lead, own)} == set(own)
    assert rm_a.portfolio_customer_ids == frozenset(own)
    assert lead.portfolio_customer_ids == frozenset(uuid.UUID(c) for c in portfolio(seeded, RM_A) | portfolio(seeded, RM_B))


async def test_NFR_005_each_store_is_its_own_database_and_the_app_role_cannot_reach_across(app, seeded, settings):
    tables = {
        db: {r["tablename"] for r in await fetch(settings, db, "SELECT tablename FROM pg_tables WHERE schemaname='public'")}
        for db in ("crm", "core_banking", "knowledge", "assistant")
    }
    assert "customers" in tables["crm"] and "customers" not in tables["core_banking"] | tables["assistant"]
    assert "facilities" in tables["core_banking"] and "facilities" not in tables["crm"]
    assert "passages" in tables["knowledge"] and "drafts" in tables["assistant"]
    # Each adapter is bound to its own store's engine only.
    assert CrmAdapter(app.state.databases).engine.url.database == "crm_test"
    assert CoreBankingAdapter(app.state.databases).engine.url.database == "core_banking_test"
    assert KnowledgeAdapter(app.state.databases, settings).engine.url.database == "knowledge_test"


async def test_FR_004_the_knowledge_adapter_keeps_restricted_documents_from_an_rm(app, seeded, settings):
    await ingest(settings)
    rm_a, lead = await principal_of(app, seeded, RM_A), await principal_of(app, seeded, TEAM_LEAD)
    knowledge = KnowledgeAdapter(app.state.databases, settings)
    [restricted] = await fetch(
        settings, "knowledge",
        "SELECT p.id FROM passages p JOIN documents d ON d.id = p.document_id WHERE d.doc_id = 'RD-10' ORDER BY p.seq LIMIT 1",
    )

    with pytest.raises(AccessDenied):
        await knowledge.passage(rm_a, restricted["id"])
    assert (await knowledge.passage(lead, restricted["id"])).doc_id == "RD-10"
    [refusal] = await audit_events(settings, "access_denied")
    assert refusal["target"] == f"passage:{restricted['id']}"

    as_rm = {d.doc_id: d for d in await knowledge.documents(rm_a)}
    assert as_rm["RD-10"].title and as_rm["RD-10"].version is None and as_rm["RD-10"].owner_dept is None
    assert as_rm["RD-02"].version is not None
    assert all(d.version is not None for d in await knowledge.documents(lead))

    question = "Can I give a long-standing Customer a discount on fees?"
    assert "RD-10" not in {p.doc_id for p in (await knowledge.retrieve(rm_a, question)).passages}
    assert (await knowledge.retrieve(rm_a, question)).excluded["restricted"] > 0
