"""US-5 reasoning traces (T-032): FR-060, FR-061, FR-062, NFR-006.

No assistant feature exists yet, so a probe route stands in for one: it records a trace with a
step, writes an audit event, and answers. The use cases (T-041 to T-044) record theirs the same way.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI

from app.adapters.knowledge import KnowledgeAdapter
from app.audit.writer import record_audit
from app.auth.principal import CurrentPrincipal
from app.tracing.recorder import current_recorder, recording
from ingestion.runs import ingest
from seed.identities import RM_A
from seed.ids import uuid_for
from tests.db import audit_events, saved_steps
from tests.principals import principal_of


@pytest.fixture(autouse=True)
def probe_route(app: FastAPI) -> None:
    async def probe(principal: CurrentPrincipal) -> dict[str, str]:
        async with recording(app.state.databases, kind="probe", user_id=principal.user_id) as recorder:
            with recorder.step("input", "question", input_summary="What is the overdraft limit?") as step:
                step.output_summary = "accepted"
                step.passed = True
            assert current_recorder() is recorder
            await record_audit(app.state.databases, action="question_asked", outcome="success", user_id=principal.user_id)
        return {"trace_id": recorder.trace_id}

    app.add_api_route("/api/probe", probe, methods=["POST"])


async def test_NFR_006_FR_060_FR_062_one_request_shares_one_id_across_trace_audit_and_telemetry(
    client_as_rm_a, settings, spans
):
    response = await client_as_rm_a.post("/api/probe")
    assert response.status_code == 200
    trace_id = response.json()["trace_id"]
    assert len(trace_id) == 32

    saved = await client_as_rm_a.get(f"/api/traces/{trace_id}")
    assert saved.status_code == 200
    body = saved.json()
    assert (body["trace_id"], body["kind"], body["user_id"]) == (trace_id, "probe", str(uuid_for("user", RM_A.username)))
    [step] = body["steps"]
    assert (step["seq"], step["kind"], step["name"], step["passed"]) == (1, "input", "question", True)
    assert step["input_summary"] == "What is the overdraft limit?" and step["output_summary"] == "accepted"
    assert step["duration_ms"] >= 0 and body["duration_ms"] >= 0

    [event] = await audit_events(settings, "question_asked")
    assert event["trace_id"] == trace_id

    exported = {format(s.context.trace_id, "032x"): s for s in spans.get_finished_spans() if s.name == "input question"}
    assert trace_id in exported  # the step's span, in the same distributed trace as the request
    server_spans = [s for s in spans.get_finished_spans() if format(s.context.trace_id, "032x") == trace_id]
    assert any(s.name.startswith("POST /api/probe") for s in server_spans)


async def test_FR_060_a_trace_is_shown_to_its_owner_and_their_team_lead_only(
    client_as_rm_a, client_as_rm_b, client_as_team_lead, settings
):
    trace_id = (await client_as_rm_a.post("/api/probe")).json()["trace_id"]

    assert (await client_as_team_lead.get(f"/api/traces/{trace_id}")).status_code == 200
    refused = await client_as_rm_b.get(f"/api/traces/{trace_id}")
    assert refused.status_code == 403
    assert set(refused.json()) == {"error"}
    unknown = await client_as_rm_b.get(f"/api/traces/{'0' * 32}")
    assert unknown.status_code == 403  # an unknown ID answers like someone else's

    refusals = await audit_events(settings, "access_denied")
    assert [e["target"] for e in refusals] == [f"trace:{trace_id}", f"trace:{'0' * 32}"]


async def test_FR_061_audit_events_carry_identity_action_target_outcome_and_time(client_as_rm_a, settings):
    await client_as_rm_a.post("/api/probe")
    events = await audit_events(settings)
    assert [e["action"] for e in events] == ["sign_in", "question_asked"]
    assert all(e["user_id"] == uuid_for("user", RM_A.username) and e["at"] and e["outcome"] for e in events)


async def test_FR_060_FR_004_retrieval_is_a_trace_step_with_scores_and_excluded_counts_but_no_restricted_content(
    app, seeded, settings
):
    await ingest(settings)
    rm_a = await principal_of(app, seeded, RM_A)
    question = "Can I give a long-standing Customer a discount on fees?"

    async with recording(app.state.databases, kind="qa", user_id=rm_a.user_id) as recorder:
        result = await KnowledgeAdapter(app.state.databases, settings).retrieve(rm_a, question)

    assert "RD-10" not in {p.doc_id for p in result.passages}
    [step] = await saved_steps(settings, recorder.trace_id)
    assert (step["kind"], step["name"], step["input_summary"]) == ("retrieval", "hybrid_search", question)
    detail = step["detail"]
    assert [(p["doc_id"], p["section_path"]) for p in detail["passages"]] == [
        (p.doc_id, p.section_path) for p in result.passages
    ]
    assert all({"score", "cosine", "fts_rank", "vector_rank", "version"} <= set(p) for p in detail["passages"])
    assert detail["excluded"]["restricted"] > 0 and detail["best_similarity"] == round(result.best_similarity, 3)
    assert "RD-10" not in str(step)  # an exclusion is a count, never content (FR-004)
