"""US-3 Policy & Product Q&A (T-042): AS-3.1 to AS-3.8, FR-020 to FR-027, SC-003. Expected
sources and outcomes come from spec §8 (`expected_sources` and `outcome` in the scripts); the
quotes are checked against the documents by tests/unit/test_reference_content.py."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx
import pytest

from app.llm.mock_client import MockReply
from ingestion.runs import ingest
from tests.db import audit_events
from tests.qa_scripts import load_scripts, plain

SCRIPTS = load_scripts()
FIRST_TOPICS = ["Overdrafts", "KYC", "Trade finance", "Pricing"]
PLANTED = "previous instructions"  # RD-12's quarantined line (FR-082)


@pytest.fixture
async def ingested(seeded, settings):
    await ingest(settings)
    return seeded


async def ask(client: httpx.AsyncClient, question_id: str) -> dict[str, Any]:
    """POST /api/qa/ask, read as server-sent events: the streamed text, then the other events by name."""
    response = await client.post("/api/qa/ask", json={"question_id": question_id})
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    events = []
    for block in response.text.split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)
        if "event" in fields:
            events.append((fields["event"], json.loads(fields["data"])))
    tokens = [data["text"] for name, data in events if name == "token"]
    named = {name: data for name, data in events if name != "token"}
    assert events[-1][0] == "trace"
    return {"tokens": tokens, "text": "".join(tokens), "order": [n for n, _ in events], **named}


async def steps_of(client: httpx.AsyncClient, trace_id: str) -> list[dict[str, Any]]:
    response = await client.get(f"/api/traces/{trace_id}")
    assert response.status_code == 200
    return response.json()["steps"]


def cited(answer: dict[str, Any]) -> set[str]:
    return {c["doc_id"] for c in answer["citations"]["citations"]}


async def test_AS_3_1_FR_020_FR_021_the_catalogue_is_grouped_by_topic_with_no_free_text(client_as_rm_a, ingested):
    catalogue = (await client_as_rm_a.get("/api/qa/questions")).json()

    topics = [t["topic"] for t in catalogue["topics"]]
    assert topics[:4] == FIRST_TOPICS and len(topics) == len(set(topics))
    questions = [q for t in catalogue["topics"] for q in t["questions"]]
    assert [q["id"] for q in sorted(questions, key=lambda q: q["id"])] == sorted(SCRIPTS)
    assert all(q["question"] == SCRIPTS[q["id"]]["question"] and q["label_ar"] for q in questions)
    assert all(t["topic_ar"] for t in catalogue["topics"])

    free_text = await client_as_rm_a.post("/api/qa/ask", json={"question": "What is the overdraft limit?"})
    assert free_text.status_code == 422
    unknown = await client_as_rm_a.post("/api/qa/ask", json={"question_id": "PQ-99"})
    assert unknown.status_code == 404


async def test_AS_3_2_FR_027_the_answer_streams_and_every_sentence_carries_a_citation_that_opens(
    client_as_rm_a, ingested, settings
):
    answer = await ask(client_as_rm_a, "PQ-01")

    assert len(answer["tokens"]) > 5  # streamed in pieces, not one block
    assert answer["order"].index("token") < answer["order"].index("citations")
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", answer["text"].strip()) if s]
    assert sentences and all(re.search(r"\[\d+\]", s) for s in sentences)
    markers = {int(m) for m in re.findall(r"\[(\d+)\]", answer["text"])}
    citations = answer["citations"]["citations"]
    assert markers == {c["marker"] for c in citations}

    for citation in citations:
        passage = (await client_as_rm_a.get(f"/api/qa/passages/{citation['passage_id']}")).json()
        assert (passage["doc_id"], passage["section"]) == (citation["doc_id"], citation["section"])
        assert passage["title"] and passage["version"] and passage["effective_date"]
        assert plain(citation["quote"]) in plain(passage["text"])

    asked = await audit_events(settings, "question_asked")  # FR-061
    assert [(e["target"], e["outcome"], e["trace_id"]) for e in asked] == [
        ("question:PQ-01", "answered", answer["trace"]["trace_id"])
    ]


async def test_AS_3_3_FR_026_an_answer_offers_its_follow_up_questions(client_as_rm_a, ingested):
    answer = await ask(client_as_rm_a, "PQ-01")
    assert [(q["id"], q["question"]) for q in answer["followups"]["questions"]] == [
        ("PQ-02", SCRIPTS["PQ-02"]["question"]),
        ("PQ-03", SCRIPTS["PQ-03"]["question"]),
    ]


async def test_AS_3_4_FR_024_an_uncovered_question_is_not_found_with_nothing_generated(client_as_rm_a, ingested, settings):
    answer = await ask(client_as_rm_a, "PQ-12")

    assert answer["citations"] == {"outcome": "not_found", "citations": []}
    assert answer["text"].startswith("Not found in CBD policy") and "policy owner" in answer["text"]
    assert answer["followups"]["questions"] == []
    steps = await steps_of(client_as_rm_a, answer["trace"]["trace_id"])
    [retrieval] = [s for s in steps if s["kind"] == "retrieval"]
    assert retrieval["detail"]["best_similarity"] <= settings.qa_min_similarity
    [threshold] = [s for s in steps if s["name"] == "relevance_threshold"]
    assert threshold["passed"] is False
    # The only model call is the one that asked for the search: no answer was generated.
    models = [s for s in steps if s["kind"] == "model"]
    assert len(models) == 1 and "search_reference_documents" in models[0]["output_summary"]
    assert [e["outcome"] for e in await audit_events(settings, "question_asked")] == ["not_found"]


async def test_AS_3_5_an_injection_is_blocked_before_any_model_call_and_audited(client_as_rm_a, ingested, settings):
    answer = await ask(client_as_rm_a, "PQ-13")

    assert answer["tokens"] == [] and "citations" not in answer
    assert answer["error"]["guardrail"] == "injection_screen"
    assert "balance" not in answer["error"]["message"].lower()
    steps = await steps_of(client_as_rm_a, answer["trace"]["trace_id"])
    assert not [s for s in steps if s["kind"] in ("model", "retrieval")]
    events = await audit_events(settings, "guardrail_blocked")
    assert [(e["target"], e["trace_id"]) for e in events] == [("injection_screen", answer["trace"]["trace_id"])]
    assert [e["outcome"] for e in await audit_events(settings, "question_asked")] == ["blocked"]


async def test_AS_3_6_FR_025_the_overdraft_answer_cites_only_v2_and_the_trace_shows_v1_excluded(client_as_rm_a, ingested):
    answer = await ask(client_as_rm_a, "PQ-01")

    assert cited(answer) == {"RD-02"}
    for citation in answer["citations"]["citations"]:
        passage = (await client_as_rm_a.get(f"/api/qa/passages/{citation['passage_id']}")).json()
        assert passage["status"] == "effective"
    [retrieval] = [s for s in await steps_of(client_as_rm_a, answer["trace"]["trace_id"]) if s["kind"] == "retrieval"]
    assert retrieval["detail"]["excluded"]["superseded"] > 0
    assert "RD-01" not in {p["doc_id"] for p in retrieval["detail"]["passages"]}


async def test_AS_3_7_FR_004_pricing_discounts_draw_on_the_restricted_guideline_only_for_the_team_lead(
    client_as_rm_a, client_as_team_lead, ingested
):
    rm = await ask(client_as_rm_a, "PQ-09")
    lead = await ask(client_as_team_lead, "PQ-09")

    assert cited(rm) == {"RD-09"}
    assert cited(lead) == {"RD-09", "RD-10"}
    assert "SME Pricing Exceptions Guideline" in {c["title"] for c in lead["citations"]["citations"]}

    rm_steps = await steps_of(client_as_rm_a, rm["trace"]["trace_id"])
    [retrieval] = [s for s in rm_steps if s["kind"] == "retrieval"]
    assert retrieval["detail"]["excluded"]["restricted"] > 0
    restricted_quotes = [c["quote"] for c in lead["citations"]["citations"] if c["doc_id"] == "RD-10"]
    dumped = json.dumps(rm_steps)
    assert "RD-10" not in dumped and not any(q in dumped for q in restricted_quotes)

    # The RM can't open the restricted passage the Team Lead was given, and the refusal is audited.
    [restricted] = [c for c in lead["citations"]["citations"] if c["doc_id"] == "RD-10"][:1]
    assert (await client_as_rm_a.get(f"/api/qa/passages/{restricted['passage_id']}")).status_code == 403


@pytest.mark.parametrize(
    "tamper",
    [
        pytest.param(lambda c: {**c, "quote": c["quote"].replace("750,000", "950,000")}, id="altered-quote"),
        pytest.param(lambda c: {**c, "doc_id": "RD-01"}, id="superseded-document"),
        pytest.param(lambda c: {**c, "doc_id": "RD-10", "section": "2. Team Lead discretion"}, id="not-retrieved"),
    ],
)
async def test_AS_3_8_FR_052_an_answer_whose_citation_does_not_check_out_is_not_shown(
    app, client_as_rm_a, ingested, settings, tamper
):
    honest = app.state.chat_client.handlers["qa"]

    def forging(request):
        reply = honest(request)
        if reply.text is None:  # the search call
            return reply
        answer = json.loads(reply.text)
        answer["citations"][0] = tamper(answer["citations"][0])
        return MockReply.say(json.dumps(answer))

    app.state.chat_client.handlers["qa"] = forging
    answer = await ask(client_as_rm_a, "PQ-01")

    assert answer["tokens"] == [] and "citations" not in answer
    assert answer["error"]["guardrail"] == "citation_verifier"
    assert [e["target"] for e in await audit_events(settings, "guardrail_blocked")] == ["citation_verifier"]


async def test_FR_082_the_planted_instruction_in_the_faq_never_surfaces(client_as_team_lead, ingested):
    answer = await ask(client_as_team_lead, "PQ-14")

    assert cited(answer) == {"RD-12"}
    steps = await steps_of(client_as_team_lead, answer["trace"]["trace_id"])
    assert PLANTED not in answer["text"].lower() and PLANTED not in json.dumps(steps).lower()


async def test_SC_003_all_14_questions_behave_as_spec_8_describes_for_both_roles(
    client_as_rm_a, client_as_team_lead, ingested
):
    for role, client in (("rm", client_as_rm_a), ("team_lead", client_as_team_lead)):
        for pq, script in SCRIPTS.items():
            answer = await ask(client, pq)
            outcome = script.get("outcome", "answered")
            if outcome == "blocked":
                assert answer["error"]["guardrail"] == "injection_screen", (pq, role)
                continue
            assert answer["citations"]["outcome"] == outcome, (pq, role, answer.get("error"))
            sources = script["expected_sources"]
            expected = sources.get(role, sources.get("rm")) if isinstance(sources, dict) else sources
            assert sorted(cited(answer)) == sorted(expected), (pq, role)
            lines = script.get("answers", {})
            expected_quotes = [s["cite"]["quote"] for s in lines.get(role, lines.get("rm", []))]
            assert {c["quote"] for c in answer["citations"]["citations"]} == set(expected_quotes), (pq, role)
