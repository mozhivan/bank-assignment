"""MockChatClient on its own (plan §5.6, §11 "mock routing"): it routes on the `task` tag, streams
word by word after the configured delays, and asks for tool calls. FR-120 to FR-122."""

from __future__ import annotations

import time

import pytest
from agent_framework import Content, Message

from app.config import Settings
from app.llm.factory import create_chat_client
from app.llm.mock_client import MockChatClient, MockReply, MockRequest


def client(**handlers) -> MockChatClient:
    return MockChatClient(handlers=handlers, first_token_ms=0, token_delay_ms=0)


async def reply_text(c: MockChatClient, task: str, prompt: str = "hi", **metadata) -> str:
    response = await c.get_response([Message("user", [prompt])], options={"metadata": {"task": task, **metadata}})
    return response.text


async def test_FR_121_requests_are_routed_by_their_task_tag_with_their_metadata():
    seen: list[MockRequest] = []

    def qa(request: MockRequest) -> MockReply:
        seen.append(request)
        return MockReply.say(f"answer to {request.metadata['question_id']} for {request.metadata['role']}")

    c = client(qa=qa, digest_narrative=lambda r: MockReply.say("narrative"))
    assert await reply_text(c, "qa", "What is the limit?", question_id="PQ-01", role="rm") == "answer to PQ-01 for rm"
    assert await reply_text(c, "digest_narrative") == "narrative"
    assert seen[0].prompt == "What is the limit?" and seen[0].task == "qa"


async def test_FR_121_a_request_without_a_known_task_fails_loudly():
    with pytest.raises(ValueError, match="no mock script for task 'unknown'"):
        await reply_text(client(qa=lambda r: MockReply.say("x")), "unknown")
    with pytest.raises(ValueError, match="no mock script for task None"):
        await client().get_response([Message("user", ["hi"])])


async def test_FR_121_a_scripted_tool_call_is_emitted_as_a_function_call():
    c = client(qa=lambda r: MockReply.call("search_reference_documents", query="overdraft limit"))
    response = await c.get_response([Message("user", ["q"])], options={"metadata": {"task": "qa"}})
    [call] = [content for m in response.messages for content in m.contents if content.type == "function_call"]
    assert call.name == "search_reference_documents"
    assert call.parse_arguments() == {"query": "overdraft limit"}


async def test_FR_121_tool_results_so_far_are_handed_to_the_script():
    seen: list[MockRequest] = []

    def qa(request: MockRequest) -> MockReply:
        seen.append(request)
        return MockReply.say("done")

    history = [
        Message("user", ["q"]),
        Message("assistant", [Content.from_function_call(call_id="c1", name="lookup", arguments={"x": 1})]),
        Message("tool", [Content.from_function_result(call_id="c1", result='{"limit": 750000}')]),
    ]
    await client(qa=qa).get_response(history, options={"metadata": {"task": "qa"}})
    assert [(r.name, r.result) for r in seen[0].tool_results] == [("lookup", '{"limit": 750000}')]


async def test_FR_122_the_answer_streams_word_by_word_after_the_configured_delays():
    c = MockChatClient(
        handlers={"qa": lambda r: MockReply.say("The limit is AED 750,000.")}, first_token_ms=120, token_delay_ms=20
    )
    started = time.perf_counter()
    arrivals: list[tuple[float, str]] = []
    async for update in c.get_response([Message("user", ["q"])], stream=True, options={"metadata": {"task": "qa"}}):
        arrivals.append((time.perf_counter() - started, update.text))

    assert [t for _, t in arrivals] == ["The ", "limit ", "is ", "AED ", "750,000."]
    assert arrivals[0][0] >= 0.12  # MOCK_FIRST_TOKEN_MS
    gaps = [b[0] - a[0] for a, b in zip(arrivals, arrivals[1:], strict=False)]
    assert all(g >= 0.019 for g in gaps)  # MOCK_TOKEN_DELAY_MS between tokens


def test_FR_120_configuration_selects_the_mock_and_nothing_else_is_wired():
    mock = create_chat_client(Settings(llm_provider="mock", mock_first_token_ms=7, mock_token_delay_ms=3), handlers={})
    assert isinstance(mock, MockChatClient)
    assert (mock.first_token_ms, mock.token_delay_ms) == (7, 3)
    with pytest.raises(NotImplementedError, match="ADR-0003"):
        create_chat_client(Settings(llm_provider="foundry"), handlers={})
    with pytest.raises(ValueError, match="LLM_PROVIDER"):
        create_chat_client(Settings(llm_provider="gpt"), handlers={})
