"""Building and running agents so their model output always goes through the guardrails
(FR-123): the prompt is masked before the model sees it (FR-050), the answer is streamed, and the
whole answer is validated against its schema before anyone sees it (FR-054). Model and tool calls
are recorded in the trace by the middleware every agent gets."""

from __future__ import annotations

import inspect
from collections.abc import Callable, Mapping, Sequence
from typing import Any, TypeVar

from agent_framework import Agent, BaseChatClient
from pydantic import BaseModel

from app.guardrails.pipeline import GuardrailPipeline
from app.llm.trace import TRACE_MIDDLEWARE

M = TypeVar("M", bound=BaseModel)


def build_agent(client: BaseChatClient, *, name: str, instructions: str, tools: Sequence[Any] = ()) -> Agent:
    return Agent(client=client, name=name, instructions=instructions, tools=list(tools), middleware=list(TRACE_MIDDLEWARE))


async def run_structured(
    agent: Agent,
    prompt: str,
    schema: type[M],
    guards: GuardrailPipeline,
    *,
    metadata: Mapping[str, Any],
    on_token: Callable[[str], Any] | None = None,
) -> M:
    """Run `agent` on the masked `prompt`, streaming, and return its output validated as `schema`.
    `metadata` carries the mock's `task` tag and its routing keys. `on_token` sees each streamed
    piece of text; it is for progress only, since nothing is valid until the whole is."""
    masked = await guards.mask(prompt)
    parts: list[str] = []
    async for update in agent.run(masked, stream=True, options={"metadata": dict(metadata)}):
        if update.text:
            parts.append(update.text)
            if on_token is not None and inspect.isawaitable(result := on_token(update.text)):
                await result
    return await guards.validate(schema, "".join(parts))
