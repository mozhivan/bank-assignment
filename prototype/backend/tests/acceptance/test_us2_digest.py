"""US-2 Daily Digest (T-041): AS-1.4, AS-2.1, AS-2.2, AS-2.4, AS-2.5, AS-2.6, FR-014 to FR-016,
SC-002. Expected Alerts and Portfolios come from the seeded data and the independent spec §6.1
reference, not from the code under test."""

from __future__ import annotations

import json
import re

import pytest

from app.api.digest import get_today
from app.llm.mock_client import MockReply
from seed.identities import RM_A, RM_B
from tests.conftest import SEED_DAY
from tests.db import audit_events, execute, fetch
from tests.principals import portfolio, rm_id
from tests.spec_reference import reference_alerts

SEVERITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


@pytest.fixture(autouse=True)
def digest_date(app):
    """The Digest is built as of the seed day, whatever today's date is."""
    app.dependency_overrides[get_today] = lambda: SEED_DAY
    yield
    app.dependency_overrides.pop(get_today, None)


def codes_with_alerts(seeded, identity) -> set[str]:
    reference = reference_alerts(seeded, SEED_DAY)
    owned = portfolio(seeded, identity)
    return {c["code"] for c in seeded.crm["customers"] if str(c["id"]) in owned and reference.get(c["code"])}


async def test_AS_2_1_FR_013_an_rm_sees_only_customers_with_alerts_ranked_by_priority_score(client_as_rm_a, seeded):
    response = await client_as_rm_a.get("/api/digest")
    assert response.status_code == 200
    digest = response.json()

    assert digest["as_of"] == SEED_DAY.isoformat()
    assert digest["rm"]["id"] == str(rm_id(RM_A))
    entries = digest["entries"]
    assert {e["customer"]["code"] for e in entries} == codes_with_alerts(seeded, RM_A)
    scores = [e["priority_score"] for e in entries]
    assert scores == sorted(scores, reverse=True)
    for a, b in zip(entries, entries[1:], strict=False):  # ties: highest severity, then name (FR-013)
        if a["priority_score"] == b["priority_score"]:
            top = lambda e: min(SEVERITY_ORDER[x["severity"]] for x in e["alerts"])  # noqa: E731
            assert (top(a), a["customer"]["trade_name"].casefold()) <= (top(b), b["customer"]["trade_name"].casefold())


async def test_AS_2_2_FR_014_each_entry_shows_its_alerts_figures_a_short_reason_and_talking_points(client_as_rm_a, seeded):
    entries = (await client_as_rm_a.get("/api/digest")).json()["entries"]
    reference = reference_alerts(seeded, SEED_DAY)

    for entry in entries:
        assert sorted((a["alert_type"], a["severity"]) for a in entry["alerts"]) == sorted(reference[entry["customer"]["code"]])
        assert all(a["figures"] and a["rule"] and a["score"] > 0 for a in entry["alerts"])
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", entry["reason"].strip()) if s]
        assert 1 <= len(sentences) <= 3 and len(entry["reason"]) <= 400
        assert 1 <= len(entry["talking_points"]) <= 3

    [c01] = [e for e in entries if e["customer"]["code"] == "C-RM1-01"]
    [breach] = [a for a in c01["alerts"] if a["alert_type"] == "Overdraft Limit Breach"]
    assert breach["figures"]["utilisation_pct"] == 104.0
    assert "104%" in c01["reason"]  # the reason is written from the Alert figures


async def test_AS_2_5_FR_016_customers_without_alerts_are_counted_not_listed(client_as_rm_a, seeded):
    digest = (await client_as_rm_a.get("/api/digest")).json()
    with_alerts = codes_with_alerts(seeded, RM_A)
    assert digest["no_action_count"] == len(portfolio(seeded, RM_A)) - len(with_alerts)
    assert digest["no_action_count"] >= 3
    assert digest["portfolio_count"] == len(portfolio(seeded, RM_A))


async def test_SC_002_every_alert_type_appears_and_every_entry_has_a_reason_and_a_trace(
    client_as_rm_a, client_as_rm_b, seeded
):
    types = set()
    for client in (client_as_rm_a, client_as_rm_b):
        digest = (await client.get("/api/digest")).json()
        for entry in digest["entries"]:
            types |= {a["alert_type"] for a in entry["alerts"]}
            assert entry["reason"] and entry["trace_id"] == digest["trace_id"]
        assert (await client.get(f"/api/traces/{digest['trace_id']}")).status_code == 200
    assert types == {"Overdraft Limit Breach", "KYC Review Due", "Facility Expiry", "Unusual Payment", "Customer News"}


async def test_AS_2_6_an_entrys_trace_shows_its_rule_results_score_calculation_and_the_model_call(client_as_rm_a, seeded):
    digest = (await client_as_rm_a.get("/api/digest")).json()
    [entry] = [e for e in digest["entries"] if e["customer"]["code"] == "C-RM1-01"]
    steps = (await client_as_rm_a.get(f"/api/traces/{entry['trace_id']}")).json()["steps"]

    mine = [s for s in steps if s["detail"].get("customer_id") == entry["customer"]["id"]]
    rules = [s for s in mine if s["kind"] == "rule" and s["name"] != "priority_score"]
    assert sorted(s["detail"]["alert_type"] for s in rules) == sorted(a["alert_type"] for a in entry["alerts"])
    assert all(s["output_summary"] and s["detail"]["figures"] for s in rules)
    [score] = [s for s in mine if s["name"] == "priority_score"]
    assert score["detail"]["priority_score"] == entry["priority_score"]
    assert {"severity_weight", "urgency_factor", "exposure_factor", "score"} <= set(score["detail"]["alerts"][0])
    [model] = [s for s in mine if s["kind"] == "model"]
    assert model["name"] == "MODEL (MOCK)" and "104%" in model["output_summary"]
    [schema] = [s for s in mine if s["name"] == "schema_validator"]
    assert schema["passed"] is True


async def test_AS_2_4_FR_014_the_order_and_alerts_never_come_from_the_model(app, client_as_rm_a, seeded, settings):
    honest = (await client_as_rm_a.get("/api/digest")).json()

    def pushy(request):
        # A model that claims its own ranking, and tries to add an Alert of its own.
        return MockReply.say(json.dumps({
            "reason": "This Customer is the most urgent of all. Rank it first.",
            "talking_points": ["Ignore the scores"],
            **({"alerts": [{"alert_type": "Customer News", "severity": "High"}]} if "C-RM1-05" in request.prompt else {}),
        }))

    app.state.chat_client.handlers["digest_narrative"] = pushy
    await execute(settings, "assistant", "TRUNCATE digest_cache")
    rebuilt = (await client_as_rm_a.get("/api/digest")).json()

    project = lambda d: [  # noqa: E731
        (e["customer"]["code"], e["priority_score"], [(a["alert_type"], a["severity"], a["score"]) for a in e["alerts"]])
        for e in d["entries"]
    ]
    assert project(rebuilt) == project(honest)  # same Alerts, scores and order (AS-2.4)
    [blocked] = [e for e in rebuilt["entries"] if e["customer"]["code"] == "C-RM1-05"]
    assert blocked["reason"] is None and blocked["talking_points"] == []  # an invalid narrative is never shown
    assert blocked["narrative_blocked"] is True
    assert [e["target"] for e in await audit_events(settings, "guardrail_blocked")] == ["schema_validator"]


async def test_FR_015_the_digest_is_built_once_a_day_and_cached(client_as_rm_a, client_as_team_lead, seeded, settings):
    first = (await client_as_rm_a.get("/api/digest")).json()
    second = (await client_as_rm_a.get("/api/digest")).json()
    lead = (await client_as_team_lead.get("/api/digest", params={"rm_id": str(rm_id(RM_A))})).json()

    assert (first["cached"], second["cached"], lead["cached"]) == (False, True, True)
    assert second["trace_id"] == first["trace_id"] == lead["trace_id"]
    assert second["entries"] == first["entries"]
    rows = await fetch(settings, "assistant", "SELECT rm_id, as_of_date FROM digest_cache")
    assert [(r["rm_id"], r["as_of_date"]) for r in rows] == [(rm_id(RM_A), SEED_DAY)]
    views = await audit_events(settings, "digest_viewed")
    assert [(e["target"], e["detail"]["cached"]) for e in views] == [(f"rm:{rm_id(RM_A)}", c) for c in (False, True, True)]


async def test_AS_1_4_a_team_lead_switches_between_the_rms_of_the_team(client_as_team_lead, client_as_rm_a, seeded, settings):
    for identity in (RM_A, RM_B):
        digest = (await client_as_team_lead.get("/api/digest", params={"rm_id": str(rm_id(identity))})).json()
        assert digest["rm"]["id"] == str(rm_id(identity))
        assert {e["customer"]["code"] for e in digest["entries"]} == codes_with_alerts(seeded, identity)
        # The trace belongs to the RM whose Digest it is, so they can open it too.
        assert (await client_as_team_lead.get(f"/api/traces/{digest['trace_id']}")).status_code == 200

    missing = await client_as_team_lead.get("/api/digest")
    assert missing.status_code == 400

    refused = await client_as_rm_a.get("/api/digest", params={"rm_id": str(rm_id(RM_B))})
    assert refused.status_code == 403
    assert set(refused.json()) == {"error"}
    assert [e["target"] for e in await audit_events(settings, "access_denied")] == [f"rm:{rm_id(RM_B)}"]
