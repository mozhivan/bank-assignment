"""The reasoning trace (plan §5.9, FR-060, AS-5.1): what ran for one assistant response, step by
step, saved to `assistant.traces` under the request's OpenTelemetry trace ID (NFR-006).

A use case wraps its work in `recording(...)`, which puts a TraceRecorder in a context variable for
the request and saves it when the block ends, even if the block fails. Anything below (guardrails,
retrieval, tools, the model client) adds steps through `current_recorder()`. Each step is also an
OpenTelemetry span, so the dashboard shows the same steps in the same distributed trace.
"""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from opentelemetry import trace

from app.db.engines import Databases
from app.db.models.assistant import Trace

logger = logging.getLogger(__name__)
_tracer = trace.get_tracer("rm-assistant.trace")
_current: ContextVar[TraceRecorder | None] = ContextVar("trace_recorder", default=None)
# Tags added to the detail of every step recorded inside `scope(...)`, such as the Customer a
# Digest entry is about. A context variable, so concurrent tasks each keep their own.
_scope: ContextVar[dict[str, Any]] = ContextVar("trace_scope", default={})

StepKind = Literal["input", "guardrail", "retrieval", "tool", "model", "rule", "output"]


@dataclass
class TraceStep:
    """One step as the trace drawer shows it. The summaries are short text, never whole payloads;
    `detail` holds structured extras such as scores or filter reasons."""

    seq: int
    kind: StepKind
    name: str
    input_summary: str | None = None
    output_summary: str | None = None
    passed: bool | None = None
    duration_ms: int = 0
    detail: dict[str, Any] = field(default_factory=dict)


class TraceRecorder:
    def __init__(self, trace_id: str, kind: str, user_id: uuid.UUID | None) -> None:
        self.trace_id, self.kind, self.user_id = trace_id, kind, user_id
        self.started_at = datetime.now(UTC)
        self._t0 = time.perf_counter()
        self.steps: list[TraceStep] = []

    @property
    def elapsed_ms(self) -> int:
        return round((time.perf_counter() - self._t0) * 1000)

    @contextmanager
    def step(self, kind: StepKind, name: str, input_summary: str | None = None) -> Iterator[TraceStep]:
        """Time a step and record it in order of starting. Set `output_summary`, `passed` and
        `detail` on the yielded step inside the block."""
        recorded = self._append(TraceStep(seq=0, kind=kind, name=name, input_summary=input_summary))
        t0 = time.perf_counter()
        with _tracer.start_as_current_span(f"{kind} {name}", attributes={"rm.trace.step.kind": kind}) as span:
            try:
                yield recorded
            finally:
                recorded.duration_ms = round((time.perf_counter() - t0) * 1000)
                if recorded.passed is not None:
                    span.set_attribute("rm.trace.step.passed", recorded.passed)

    def add(self, kind: StepKind, name: str, **fields: Any) -> TraceStep:
        """Record a step that has already happened (no timing of its own)."""
        return self._append(TraceStep(seq=0, kind=kind, name=name, **fields))

    def _append(self, step: TraceStep) -> TraceStep:
        step.seq = len(self.steps) + 1
        step.detail = {**_scope.get(), **step.detail}
        self.steps.append(step)
        return step

    def to_row(self) -> Trace:
        return Trace(
            trace_id=self.trace_id,
            user_id=self.user_id,
            kind=self.kind,
            steps=[asdict(s) for s in self.steps],
            started_at=self.started_at,
            duration_ms=self.elapsed_ms,
        )


def current_recorder() -> TraceRecorder | None:
    return _current.get()


@contextmanager
def scope(**tags: Any) -> Iterator[None]:
    """Tag every step recorded inside the block, so one trace can hold several entries' steps
    and the trace drawer can show one entry's (for example `customer_id=...`)."""
    token = _scope.set({**_scope.get(), **{k: str(v) for k, v in tags.items()}})
    try:
        yield
    finally:
        _scope.reset(token)


@asynccontextmanager
async def recording(databases: Databases, kind: str, user_id: uuid.UUID | None) -> AsyncIterator[TraceRecorder]:
    """Record one assistant response. Inside a request the trace ID is the request's; elsewhere
    (jobs, tests) a root span is started so there is always one."""
    with _tracer.start_as_current_span(f"assistant {kind}") as span:
        recorder = TraceRecorder(format(span.get_span_context().trace_id, "032x"), kind, user_id)
        token = _current.set(recorder)
        try:
            yield recorder
        finally:
            _current.reset(token)
            try:
                async with databases.session_factories["assistant"]() as db, db.begin():
                    await db.merge(recorder.to_row())
            except Exception:  # a lost trace must not fail the response it describes
                logger.exception("could not save trace %s", recorder.trace_id)
