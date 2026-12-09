# Microsoft Agent Framework for Python: the API the prototype uses

**Established:** 2026-12-09, by spike T-003 ([`prototype/backend/spikes/maf_spike.py`](../../prototype/backend/spikes/maf_spike.py)).
**Source:** the installed `agent-framework-core` 1.27.0 package (read and run), not blog posts or older docs. **Confidence:** high for 1.27.0; the names below were all exercised by the spike.

## Packages

| Package | Version | Why |
|---|---|---|
| `agent-framework-core` | 1.27.0 | Agents, chat clients, tools, workflows, checkpoints, telemetry. The `agent-framework` meta-package pulls in `[all]` (about 30 provider packages); the prototype needs only `core`. |
| `opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-grpc` | 1.46.1 | Export to the Aspire Dashboard |
| `opentelemetry-instrumentation-logging` | 0.67b1 | Required by `configure_otel_providers()` with SDK 1.46 or later, or it raises `ModuleNotFoundError` |
| `fastembed` | 0.9.1 | Lists `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`: 384 dimensions, 0.22 GB, Apache-2.0 (plan §2) |

A Foundry client for production would come from `agent-framework-foundry` (ADR-0003); it isn't installed.

## A custom chat client (FR-120)

```python
from agent_framework import BaseChatClient, ChatMiddlewareLayer, FunctionInvocationLayer
from agent_framework.observability import ChatTelemetryLayer

class MockChatClient(FunctionInvocationLayer, ChatMiddlewareLayer, ChatTelemetryLayer, BaseChatClient):
    OTEL_PROVIDER_NAME = "mock"
    def _inner_get_response(self, *, messages, stream, options, **kwargs): ...
```

- The layer order is the one MAF's own clients use (`OllamaChatClient`). `BaseChatClient` alone has no function calling, middleware or telemetry.
- `_inner_get_response` is **not** `async`. With `stream=True` it returns `self._build_response_stream(async_iterator_of_ChatResponseUpdate)`; otherwise an awaitable `ChatResponse` (`ChatResponse.from_updates(updates)` works). Call `await self._validate_options(options)` first.
- The offered tools are in `options["tools"]`. To call one, yield `ChatResponseUpdate(role="assistant", contents=[Content.from_function_call(call_id=..., name=..., arguments={...})])`. `FunctionInvocationLayer` runs the tool and calls the client again with a `function_result` content (`content.type == "function_result"`, value in `.result`).
- Text: `Content.from_text("...")`. The model name in `ChatResponseUpdate(model=...)` names the span (`chat mock-1`).

## Agents and tools

- `@tool(name=..., description=...)` on a plain function makes a `FunctionTool`; the schema comes from the type hints.
- `Agent(client=..., instructions=..., name=..., tools=[...])`. `agent.run(text, stream=True)` is an async iterator of `AgentResponseUpdate`; `update.text` is the streamed text.

## Workflows and the human-in-the-loop pause (FR-036)

- Executors subclass `Executor` (`super().__init__(id="...")`). A method decorated `@handler` takes `(self, message: T, ctx: WorkflowContext[OutT])`; the message type comes from the annotation. `WorkflowContext[None, W]` means "yields workflow output of type W".
- `ctx.send_message(x)` sends along the edges; `ctx.yield_output(x)` produces workflow output.
- **Pause:** `await ctx.request_info(request_payload, ResponseType)`. The answer arrives in a method decorated `@response_handler` with `(self, original_request: Req, response: Resp, ctx)`.
- `WorkflowBuilder(name=..., start_executor=..., checkpoint_storage=...).add_edge(a, b).build()`. The name groups checkpoints, so it must stay stable across versions.
- `await workflow.run(message)` returns a `WorkflowRunResult` (a list of `WorkflowEvent`). Paused: `result.get_final_state() == WorkflowRunState.IDLE_WITH_PENDING_REQUESTS`, and events with `type == "request_info"` carry `.request_id`.
- **Resume in a new process:** build the same workflow again, then `await workflow.run(checkpoint_id=..., responses={request_id: answer})`. `result.get_outputs()` holds the output.

## Checkpoints in Postgres (FR-036)

- `CheckpointStorage` is a `Protocol` with six async methods: `save(checkpoint) -> id`, `load(id)`, `list_checkpoints(*, workflow_name)`, `delete(id) -> bool`, `get_latest(*, workflow_name)`, `list_checkpoint_ids(*, workflow_name)`. No base class needed.
- `WorkflowCheckpoint.to_dict()` / `.from_dict()`. Values in it (for example the request payloads) must go through `encode_checkpoint_value` / `decode_checkpoint_value`, which pickle non-JSON values into base64. They live in `agent_framework._workflows._checkpoint_encoding`, a private module, as `FileCheckpointStorage` uses them; there is no public alias in 1.27.0.
- Unpickling is restricted: application types in a checkpoint must be registered with `register_checkpoint_type(cls)`, or loading fails.
- `checkpoint.pending_request_info_events` maps request IDs to the open requests.

## Telemetry (NFR-006)

- `from agent_framework.observability import configure_otel_providers, get_tracer`. `configure_otel_providers(service_name=..., otlp_endpoint="http://aspire-dashboard:18889")` sets up traces, metrics and logs over OTLP/gRPC. Call it once at start-up. Shut the tracer provider down before a short process exits, or spans are lost.
- Spans MAF emits on its own: `invoke_workflow <name>`, `workflow.build`, `executor.process <id>`, `edge_group.process ...`, `message.send`, `invoke_agent <name>`, `chat <model>` (from `ChatTelemetryLayer`, provider `mock`) and `execute_tool <name>`.
- The Aspire Dashboard 13.6 serves what it received at `GET /api/telemetry/traces` (OTLP JSON), which is handy for tests and checks.
