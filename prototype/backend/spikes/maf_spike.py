# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "agent-framework-core==1.27.0",
#     "asyncpg==0.32.0",
#     "opentelemetry-sdk==1.46.1",
#     "opentelemetry-exporter-otlp-proto-grpc==1.46.1",
#     "opentelemetry-instrumentation-logging==0.67b1",
# ]
# ///
"""Spike T-003: can Microsoft Agent Framework (MAF) carry the prototype? (plan §15, R-1)

Proves five behaviours with no real model:

1. a custom mock chat client that streams its answer
2. the mock emits a function call, and an agent tool executes it
3. a two-step workflow that pauses for a person's decision (human in the loop)
4. the paused workflow is saved to Postgres through a custom checkpoint storage,
   the process exits, and a new process resumes it
5. OpenTelemetry spans for the workflow, the agent, the mock model and the tool,
   exported to the Aspire Dashboard over OTLP

Run it against the Compose stack (``make up``), from ``prototype/backend``::

    uv run spikes/maf_spike.py all            # start, then resume in a second process
    uv run spikes/maf_spike.py start          # runs to the pause, saves, exits
    uv run spikes/maf_spike.py resume approve # new process: loads, answers, finishes

``SPIKE_PG_DSN`` and ``OTEL_EXPORTER_OTLP_ENDPOINT`` default to the published host ports.
This file is throwaway evidence; the real client is built in T-034 and the real
workflows in T-041 and T-044.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import uuid
from collections.abc import AsyncIterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, ClassVar

import asyncpg
from agent_framework import (
    Agent,
    BaseChatClient,
    ChatMiddlewareLayer,
    ChatResponse,
    ChatResponseUpdate,
    CheckpointID,
    Content,
    Executor,
    FunctionInvocationLayer,
    Message,
    WorkflowBuilder,
    WorkflowCheckpoint,
    WorkflowContext,
    handler,
    register_checkpoint_type,
    response_handler,
    tool,
)
from agent_framework._workflows._checkpoint_encoding import (  # no public alias in 1.27.0
    decode_checkpoint_value,
    encode_checkpoint_value,
)
from agent_framework.observability import ChatTelemetryLayer, configure_otel_providers, get_tracer

PG_DSN = os.environ.get("SPIKE_PG_DSN", "postgresql://postgres:postgres@localhost:5432/assistant_test")
OTLP = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:18889")
WORKFLOW_NAME = "spike_followup"


# --------------------------------------------------------------------------- 1 + 2: mock client


class MockChatClient(FunctionInvocationLayer, ChatMiddlewareLayer, ChatTelemetryLayer, BaseChatClient):
    """Scripted model. Composed from the same layers as MAF's own clients (e.g. Ollama), so
    function invocation, middleware and GenAI telemetry come from MAF, not from this class.

    Turn 1 (no tool result yet, and a tool is offered): emit a function call.
    Turn 2 (tool result present): stream a text answer, word by word, that uses the result.
    """

    OTEL_PROVIDER_NAME: ClassVar[str] = "mock"

    def _inner_get_response(self, *, messages: Sequence[Message], stream: bool, options: Mapping[str, Any], **kwargs: Any):
        tool_result = next(
            (c.result for m in reversed(messages) for c in m.contents if c.type == "function_result"), None
        )
        tools = options.get("tools") or []

        if tool_result is None and tools:
            call = Content.from_function_call(
                call_id=f"call_{uuid.uuid4().hex[:8]}", name="lookup_customer", arguments={"customer": "Al Noor Trading"}
            )
            updates = [ChatResponseUpdate(role="assistant", contents=[call], model="mock-1")]
        else:
            text = f"Draft call report. Customer facts from the tool: {tool_result}. Next step: send pricing."
            updates = [
                ChatResponseUpdate(role="assistant", contents=[Content.from_text(word + " ")], model="mock-1")
                for word in text.split()
            ]

        if stream:

            async def _stream() -> AsyncIterable[ChatResponseUpdate]:
                await self._validate_options(options)
                for update in updates:
                    await asyncio.sleep(0.01)  # stands in for MOCK_TOKEN_DELAY_MS
                    yield update

            return self._build_response_stream(_stream())

        async def _get() -> ChatResponse:
            await self._validate_options(options)
            return ChatResponse.from_updates(updates)

        return _get()


@tool(name="lookup_customer", description="Look up a Customer's key facts in the CRM.")
def lookup_customer(customer: str) -> str:
    return json.dumps({"customer": customer, "rm": "rm.a", "overdraft_limit_aed": 250000})


# --------------------------------------------------------------------------- 3: two-step workflow


@dataclass
class ApprovalRequest:
    draft: str


@dataclass
class Decision:
    approved: bool


# Request and response payloads are pickled into the checkpoint; only registered types load back.
register_checkpoint_type(ApprovalRequest)
register_checkpoint_type(Decision)


class DraftStep(Executor):
    """Step 1: the agent (mock + tool) drafts, streaming; then the workflow pauses for the RM."""

    def __init__(self, agent: Agent) -> None:
        super().__init__(id="draft")
        self._agent = agent

    @handler
    async def draft(self, notes: str, ctx: WorkflowContext[str]) -> None:
        chunks: list[str] = []
        async for update in self._agent.run(notes, stream=True):
            if update.text:
                chunks.append(update.text)
                print(f"  [stream] {update.text!r}", flush=True)
        await ctx.request_info(ApprovalRequest(draft="".join(chunks).strip()), Decision)

    @response_handler
    async def on_decision(self, original: ApprovalRequest, decision: Decision, ctx: WorkflowContext[str]) -> None:
        await ctx.send_message(original.draft if decision.approved else "")


class CommitStep(Executor):
    """Step 2: commit the approved Draft, or discard it."""

    def __init__(self) -> None:
        super().__init__(id="commit")

    @handler
    async def commit(self, draft: str, ctx: WorkflowContext[None, str]) -> None:
        await ctx.yield_output(f"COMMITTED: {draft}" if draft else "DISCARDED")


# --------------------------------------------------------------------------- 4: Postgres checkpoints


class PostgresCheckpointStorage:
    """Implements MAF's CheckpointStorage protocol on one table in the assistant database."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    async def _conn(self) -> asyncpg.Connection:
        conn = await asyncpg.connect(self._dsn)
        await conn.execute(
            """CREATE TABLE IF NOT EXISTS spike_workflow_checkpoints (
                   checkpoint_id text PRIMARY KEY,
                   workflow_name text NOT NULL,
                   created_at    timestamptz NOT NULL DEFAULT now(),
                   payload       jsonb NOT NULL)"""
        )
        return conn

    async def save(self, checkpoint: WorkflowCheckpoint) -> CheckpointID:
        payload = json.dumps(encode_checkpoint_value(checkpoint.to_dict()))
        conn = await self._conn()
        try:
            await conn.execute(
                "INSERT INTO spike_workflow_checkpoints (checkpoint_id, workflow_name, payload) VALUES ($1, $2, $3)"
                " ON CONFLICT (checkpoint_id) DO UPDATE SET payload = EXCLUDED.payload",
                checkpoint.checkpoint_id,
                checkpoint.workflow_name,
                payload,
            )
        finally:
            await conn.close()
        return checkpoint.checkpoint_id

    @staticmethod
    def _decode(payload: str) -> WorkflowCheckpoint:
        return WorkflowCheckpoint.from_dict(decode_checkpoint_value(json.loads(payload)))

    async def load(self, checkpoint_id: CheckpointID) -> WorkflowCheckpoint:
        conn = await self._conn()
        try:
            payload = await conn.fetchval(
                "SELECT payload FROM spike_workflow_checkpoints WHERE checkpoint_id = $1", checkpoint_id
            )
        finally:
            await conn.close()
        if payload is None:
            raise KeyError(checkpoint_id)
        return self._decode(payload)

    async def list_checkpoints(self, *, workflow_name: str) -> list[WorkflowCheckpoint]:
        conn = await self._conn()
        try:
            rows = await conn.fetch(
                "SELECT payload FROM spike_workflow_checkpoints WHERE workflow_name = $1 ORDER BY created_at",
                workflow_name,
            )
        finally:
            await conn.close()
        return [self._decode(r["payload"]) for r in rows]

    async def delete(self, checkpoint_id: CheckpointID) -> bool:
        conn = await self._conn()
        try:
            status = await conn.execute("DELETE FROM spike_workflow_checkpoints WHERE checkpoint_id = $1", checkpoint_id)
        finally:
            await conn.close()
        return status.endswith(" 1")

    async def get_latest(self, *, workflow_name: str) -> WorkflowCheckpoint | None:
        checkpoints = await self.list_checkpoints(workflow_name=workflow_name)
        return checkpoints[-1] if checkpoints else None

    async def list_checkpoint_ids(self, *, workflow_name: str) -> list[CheckpointID]:
        return [c.checkpoint_id for c in await self.list_checkpoints(workflow_name=workflow_name)]


# --------------------------------------------------------------------------- wiring


def build_workflow(storage: PostgresCheckpointStorage):
    agent = Agent(client=MockChatClient(), instructions="Draft a call report.", name="followup_agent", tools=[lookup_customer])
    draft, commit = DraftStep(agent), CommitStep()
    return (
        WorkflowBuilder(name=WORKFLOW_NAME, start_executor=draft, checkpoint_storage=storage)
        .add_edge(draft, commit)
        .build()
    )


async def start() -> None:
    storage = PostgresCheckpointStorage(PG_DSN)
    workflow = build_workflow(storage)
    with get_tracer().start_as_current_span("spike start"):
        result = await workflow.run("Met Al Noor Trading. They need trade finance pricing.")
    pending = [e for e in result if e.type == "request_info"]
    latest = await storage.get_latest(workflow_name=WORKFLOW_NAME)
    print(f"[start] state={result.get_final_state()} pending={[e.request_id for e in pending]}")
    print(f"[start] saved checkpoint {latest.checkpoint_id if latest else None}; process exits now")


async def resume(answer: str) -> None:
    storage = PostgresCheckpointStorage(PG_DSN)
    workflow = build_workflow(storage)  # a fresh instance in a fresh process
    latest = await storage.get_latest(workflow_name=WORKFLOW_NAME)
    if latest is None:
        sys.exit("[resume] no checkpoint in Postgres; run 'start' first")
    request_ids = list(latest.pending_request_info_events)
    print(f"[resume] loaded checkpoint {latest.checkpoint_id}, pending requests {request_ids}")
    responses = {rid: Decision(approved=answer == "approve") for rid in request_ids}
    with get_tracer().start_as_current_span("spike resume"):
        result = await workflow.run(checkpoint_id=latest.checkpoint_id, responses=responses)
    print(f"[resume] state={result.get_final_state()} outputs={result.get_outputs()}")


async def reset() -> None:
    conn = await asyncpg.connect(PG_DSN)
    try:
        await conn.execute("DROP TABLE IF EXISTS spike_workflow_checkpoints")
    finally:
        await conn.close()


def main(argv: list[str]) -> None:
    mode = argv[0] if argv else "all"
    if mode == "all":
        # Separate processes, so nothing survives in memory between the pause and the resume.
        asyncio.run(reset())
        subprocess.run([sys.executable, __file__, "start"], check=True)
        subprocess.run([sys.executable, __file__, "resume", "approve"], check=True)
        return
    configure_otel_providers(service_name="maf-spike", otlp_endpoint=OTLP, enable_sensitive_data=True)
    try:
        asyncio.run(start() if mode == "start" else resume(argv[1] if len(argv) > 1 else "approve"))
    finally:
        from opentelemetry import trace

        trace.get_tracer_provider().shutdown()  # flush spans before the process exits


if __name__ == "__main__":
    main(sys.argv[1:])
