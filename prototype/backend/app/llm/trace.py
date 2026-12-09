"""Model and tool calls in the reasoning trace (AS-5.1, FR-062): MAF middleware that records one
`model` step per chat call and one `tool` step per tool call into the current trace. It sits on the
agent, not in the client, so a production client would be traced the same way. A call to the mock
is named "MODEL (MOCK)"."""

from __future__ import annotations

import json
import time
from collections.abc import Sequence
from typing import Any

from agent_framework import (
    ChatContext,
    ChatResponse,
    FunctionInvocationContext,
    Message,
    chat_middleware,
    function_middleware,
)
from pydantic import BaseModel

from app.tracing.recorder import TraceStep, current_recorder

SUMMARY_CHARS = 500


def summarize(value: Any) -> str:
    """Short text for a trace summary: JSON for structures, cut to SUMMARY_CHARS."""
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    if isinstance(value, str):
        text = value
    else:
        try:
            text = json.dumps(value, ensure_ascii=False, default=str)
        except TypeError:
            text = str(value)
    return text if len(text) <= SUMMARY_CHARS else text[: SUMMARY_CHARS - 1] + "…"


def _latest_message(messages: Sequence[Message]) -> str:
    """What the model is answering: the (masked) prompt, or the tool result it was handed."""
    if not messages:
        return ""
    last = messages[-1]
    return summarize(last.text or [c.to_dict() for c in last.contents])


def _describe(response: ChatResponse) -> str:
    calls = [c.name for m in response.messages for c in m.contents if c.type == "function_call"]
    return f"tool call: {', '.join(calls)}" if calls else summarize(response.text)


@chat_middleware
async def record_model_call(context: ChatContext, call_next) -> None:
    recorder = current_recorder()
    if recorder is None:
        await call_next()
        return
    provider = getattr(context.client, "OTEL_PROVIDER_NAME", "unknown")
    metadata = (context.options or {}).get("metadata") or {}
    step = recorder.add(
        "model",
        "MODEL (MOCK)" if provider == "mock" else "MODEL",
        input_summary=_latest_message(context.messages),
        detail={"provider": provider, "task": metadata.get("task")},
    )
    started = time.perf_counter()

    def finish(response: ChatResponse) -> ChatResponse:
        _finish(step, response, started)
        return response

    if context.stream:
        context.stream_result_hooks.append(finish)
    await call_next()
    if not context.stream and isinstance(context.result, ChatResponse):
        _finish(step, context.result, started)


def _finish(step: TraceStep, response: ChatResponse, started: float) -> None:
    step.duration_ms = round((time.perf_counter() - started) * 1000)
    step.output_summary = _describe(response)
    step.detail["model"] = response.model


@function_middleware
async def record_tool_call(context: FunctionInvocationContext, call_next) -> None:
    recorder = current_recorder()
    if recorder is None:
        await call_next()
        return
    with recorder.step("tool", context.function.name, input_summary=summarize(context.arguments)) as step:
        await call_next()
        step.output_summary = summarize(context.result)


TRACE_MIDDLEWARE = (record_model_call, record_tool_call)
