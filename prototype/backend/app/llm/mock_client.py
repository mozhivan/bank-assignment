"""MockChatClient (plan §5.6, FR-120 to FR-122): stands in for the production model behind MAF's
chat-client interface, so agents can't tell it from a real one (ADR-0003).

It is built from the same layers as MAF's own clients, so function invocation, middleware and
GenAI telemetry come from MAF: the tool-calling loop really runs (FR-121), and every call is a
`chat mock-1` span with provider `mock` (FR-062).

Each agent tags its requests with a `task` in the chat options' metadata (`qa`,
`digest_narrative`, `followup_extract`), and the mock hands the request to that task's script:
a function from `MockRequest` to `MockReply`. The use cases register their scripts (T-041 to
T-043). A reply is either text, streamed word by word after `MOCK_FIRST_TOKEN_MS` and then
`MOCK_TOKEN_DELAY_MS` per word (FR-122), or a call to one of the offered tools.
"""

from __future__ import annotations

import asyncio
import re
import uuid
from collections.abc import AsyncIterable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar

from agent_framework import (
    BaseChatClient,
    ChatMiddlewareLayer,
    ChatResponse,
    ChatResponseUpdate,
    Content,
    FunctionInvocationLayer,
    Message,
)
from agent_framework.observability import ChatTelemetryLayer

MOCK_MODEL = "mock-1"


@dataclass(frozen=True)
class ToolResult:
    name: str
    result: Any


@dataclass(frozen=True)
class MockRequest:
    """What a task script sees: its tag and metadata, the latest user prompt, the offered tools and
    the tool results so far, oldest first."""

    task: str
    metadata: Mapping[str, Any]
    prompt: str
    tools: tuple[str, ...]
    tool_results: tuple[ToolResult, ...]


@dataclass(frozen=True)
class MockReply:
    text: str | None = None
    tool_name: str | None = None
    tool_arguments: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def say(cls, text: str) -> MockReply:
        return cls(text=text)

    @classmethod
    def call(cls, tool_name: str, **arguments: Any) -> MockReply:
        return cls(tool_name=tool_name, tool_arguments=arguments)


TaskScript = Callable[[MockRequest], MockReply]


def tokens(text: str) -> list[str]:
    """Word by word, each word keeping the whitespace after it, so joining them gives the text."""
    return re.findall(r"\s*\S+\s*", text) if text.strip() else [text]


class MockChatClient(FunctionInvocationLayer, ChatMiddlewareLayer, ChatTelemetryLayer, BaseChatClient):
    OTEL_PROVIDER_NAME: ClassVar[str] = "mock"

    def __init__(self, handlers: Mapping[str, TaskScript], first_token_ms: int, token_delay_ms: int, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.handlers = dict(handlers)
        self.first_token_ms, self.token_delay_ms = first_token_ms, token_delay_ms

    def _inner_get_response(
        self, *, messages: Sequence[Message], stream: bool, options: Mapping[str, Any], **kwargs: Any
    ):
        updates = self._updates(self._route(messages, options))

        if stream:

            async def _stream() -> AsyncIterable[ChatResponseUpdate]:
                await self._validate_options(options)
                for i, update in enumerate(updates):
                    await asyncio.sleep((self.first_token_ms if i == 0 else self.token_delay_ms) / 1000)
                    yield update

            return self._build_response_stream(_stream())

        async def _get() -> ChatResponse:
            await self._validate_options(options)
            await asyncio.sleep(self.first_token_ms / 1000)
            return ChatResponse.from_updates(updates)

        return _get()

    def _route(self, messages: Sequence[Message], options: Mapping[str, Any]) -> MockReply:
        metadata = dict(options.get("metadata") or {})
        task = metadata.get("task")
        script = self.handlers.get(task) if isinstance(task, str) else None
        if script is None:
            raise ValueError(f"no mock script for task {task!r}; known: {sorted(self.handlers)}")
        names = {c.call_id: c.name for m in messages for c in m.contents if c.type == "function_call"}
        request = MockRequest(
            task=task,
            metadata=metadata,
            prompt=next((m.text for m in reversed(messages) if m.role == "user"), ""),
            tools=tuple(getattr(t, "name", str(t)) for t in options.get("tools") or ()),
            tool_results=tuple(
                ToolResult(names.get(c.call_id, "?"), c.result)
                for m in messages
                for c in m.contents
                if c.type == "function_result"
            ),
        )
        return script(request)

    @staticmethod
    def _updates(reply: MockReply) -> list[ChatResponseUpdate]:
        if reply.tool_name is not None:
            call = Content.from_function_call(
                call_id=f"call_{uuid.uuid4().hex[:12]}", name=reply.tool_name, arguments=reply.tool_arguments
            )
            return [ChatResponseUpdate(role="assistant", contents=[call], model=MOCK_MODEL)]
        return [
            ChatResponseUpdate(role="assistant", contents=[Content.from_text(token)], model=MOCK_MODEL)
            for token in tokens(reply.text or "")
        ]
