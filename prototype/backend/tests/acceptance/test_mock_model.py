"""An agent on the mock model (T-034): it streams, calls a real tool through MAF's tool loop and
returns schema-valid output, all inside a recorded trace that shows "MODEL (MOCK)" and in
telemetry spans labelled mock. FR-120 to FR-123, FR-062, AS-5.1."""

from __future__ import annotations

import json

import pytest
from agent_framework import tool
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from app.agents.runner import build_agent, run_structured
from app.guardrails.pipeline import GuardrailPipeline
from app.guardrails.result import GuardrailBlocked
from app.llm.factory import create_chat_client
from app.llm.mock_client import MockReply, MockRequest
from app.schemas.llm import DigestNarrative
from app.tracing.recorder import recording
from seed.identities import RM_A
from seed.ids import uuid_for
from tests.db import fetch

USER = uuid_for("user", RM_A.username)  # traces belong to a seeded user
_EXPORTER = InMemorySpanExporter()


@pytest.fixture
def spans(app) -> InMemorySpanExporter:
    provider = trace.get_tracer_provider()
    assert isinstance(provider, TracerProvider)
    if not getattr(provider, "_mock_test_exporter", None):
        provider.add_span_processor(SimpleSpanProcessor(_EXPORTER))
        provider._mock_test_exporter = _EXPORTER
    _EXPORTER.clear()
    return _EXPORTER


@tool(name="overdraft_position", description="The Customer's overdraft limit and drawn amount.")
def overdraft_position(customer_code: str) -> str:
    return json.dumps({"customer_code": customer_code, "limit_aed": 750000, "utilised_aed": 780000})


def narrative_script(request: MockRequest) -> MockReply:
    """Asks for the tool first, then writes the narrative from its result, as the Digest's will."""
    if not request.tool_results:
        return MockReply.call("overdraft_position", customer_code=request.metadata["customer_code"])
    facts = json.loads(request.tool_results[-1].result)
    utilisation = round(100 * facts["utilised_aed"] / facts["limit_aed"])
    return MockReply.say(json.dumps({
        "reason": f"Overdraft at {utilisation}% of its AED {facts['limit_aed']:,} limit.",
        "talking_points": ["Agree a plan to bring the overdraft back within its limit"],
    }))


async def saved_steps(settings, trace_id: str) -> list[dict]:
    [row] = await fetch(settings, "assistant", "SELECT steps FROM traces WHERE trace_id = :t", t=trace_id)
    return row["steps"]


async def test_FR_120_FR_121_FR_122_FR_123_an_agent_on_the_mock_streams_calls_a_tool_and_returns_valid_output(
    app, seeded, settings, spans
):
    client = create_chat_client(
        settings.model_copy(update={"mock_first_token_ms": 5, "mock_token_delay_ms": 1}),
        handlers={"digest_narrative": narrative_script},
    )
    agent = build_agent(client, name="digest", instructions="Explain the Alerts.", tools=[overdraft_position])
    tokens: list[str] = []

    async with recording(app.state.databases, kind="digest", user_id=USER) as recorder:
        guards = GuardrailPipeline(app.state.databases, settings, USER)
        narrative = await run_structured(
            agent, "Customer C-RM1-01, contact fatima.k@gulfpack.ae", DigestNarrative, guards,
            metadata={"task": "digest_narrative", "customer_code": "C-RM1-01"}, on_token=tokens.append,
        )

    assert narrative == DigestNarrative(
        reason="Overdraft at 104% of its AED 750,000 limit.",
        talking_points=["Agree a plan to bring the overdraft back within its limit"],
    )
    assert len(tokens) > 5  # streamed word by word (FR-122), and the words make up the output
    assert json.loads("".join(tokens)) == narrative.model_dump()

    steps = await saved_steps(settings, recorder.trace_id)
    assert [(s["kind"], s["name"]) for s in steps] == [
        ("guardrail", "pii_masker"),
        ("model", "MODEL (MOCK)"),
        ("tool", "overdraft_position"),
        ("model", "MODEL (MOCK)"),
        ("guardrail", "schema_validator"),
    ]
    first_call, tool_step, answer = steps[1], steps[2], steps[3]
    assert first_call["input_summary"].endswith("[EMAIL_1]")  # the model only saw masked text (FR-050)
    assert "fatima" not in json.dumps(steps)
    assert first_call["detail"]["provider"] == "mock" and first_call["detail"]["model"] == "mock-1"
    assert first_call["output_summary"] == "tool call: overdraft_position"
    assert json.loads(tool_step["input_summary"]) == {"customer_code": "C-RM1-01"}
    assert "780000" in tool_step["output_summary"]
    assert answer["output_summary"].startswith('{"reason": "Overdraft at 104%')
    assert steps[-1]["passed"] is True  # the mock's output went through the guardrails (FR-123)

    model_spans = [s for s in spans.get_finished_spans() if s.name == "chat mock-1"]
    assert len(model_spans) == 2
    assert all(format(s.context.trace_id, "032x") == recorder.trace_id for s in model_spans)
    assert {s.attributes.get("gen_ai.provider.name") or s.attributes.get("gen_ai.system") for s in model_spans} == {"mock"}
    assert any(s.name == "execute_tool overdraft_position" for s in spans.get_finished_spans())


async def test_FR_123_mock_output_that_breaks_its_schema_is_blocked_like_a_real_models(app, seeded, settings):
    client = create_chat_client(
        settings.model_copy(update={"mock_first_token_ms": 0, "mock_token_delay_ms": 0}),
        handlers={"digest_narrative": lambda r: MockReply.say('{"reason": "x", "talking_points": [], "rank": 1}')},
    )
    agent = build_agent(client, name="digest", instructions="Explain the Alerts.")

    with pytest.raises(GuardrailBlocked):
        async with recording(app.state.databases, kind="digest", user_id=USER) as recorder:
            await run_structured(
                agent, "Customer C-RM1-01", DigestNarrative, GuardrailPipeline(app.state.databases, settings, USER),
                metadata={"task": "digest_narrative"},
            )

    steps = await saved_steps(settings, recorder.trace_id)
    assert (steps[-1]["name"], steps[-1]["passed"]) == ("schema_validator", False)
