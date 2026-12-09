"""Post-Meeting Follow-up as a MAF workflow (plan §5.5, FR-036, FR-040 to FR-044, ADR-0002):

    GuardInput → Extract → Normalise → AwaitDecision ⇒ (RM decides) ⇒ Commit or Discard

The run starts with `POST /followup` and pauses in `AwaitDecision` after storing the Drafts, with a
MAF human-in-the-loop request. Its checkpoints are in Postgres, keyed by the batch, so the RM's
decision resumes it from any process, after a reload or a restart (AS-4.6). The steps before the
pause share one request's live objects (the guardrails' mask map, the Principal); the decision
steps get the deciding RM's.

Only `Commit`, reached only through the owning RM's approval, writes to the CRM, and it writes
the batch as stored, with the RM's edits (FR-042, FR-044). The CRM write comes first and is
idempotent on `batch_id`, then the Drafts are marked approved; `followup/reconcile.py` finishes a
batch that stopped between the two.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from agent_framework import (
    BaseChatClient,
    Executor,
    WorkflowBuilder,
    WorkflowContext,
    WorkflowRunState,
    handler,
    register_checkpoint_type,
    response_handler,
)

from app.adapters.crm import CrmAdapter, FollowUpCommit
from app.agents.checkpoints import PostgresCheckpointStorage
from app.agents.followup_extract import FollowUpContext, extract, guard_input, normalise
from app.audit.writer import record_audit
from app.config import Settings
from app.db.engines import Databases
from app.followup.drafts import load_batch, mark_decided, save_batch
from app.guardrails.pipeline import GuardrailPipeline
from app.guardrails.result import GuardrailBlocked
from app.schemas.followup import FollowUpRequest
from app.schemas.llm import FollowUpExtraction

if TYPE_CHECKING:
    from app.auth.principal import Principal

WORKFLOW_NAME = "post_meeting_followup"  # groups the checkpoints: keep it stable


@dataclass(frozen=True)
class DecisionRequest:
    batch_id: str


@dataclass(frozen=True)
class Decision:
    approved: bool
    decided_by: str


# Request and response payloads are pickled into checkpoints; only registered types load back.
register_checkpoint_type(DecisionRequest)
register_checkpoint_type(Decision)


@dataclass
class StartRun:
    """The live objects the steps before the pause need; absent when a decision resumes a run."""

    principal: Principal
    request: FollowUpRequest
    context: FollowUpContext
    guards: GuardrailPipeline
    chat_client: BaseChatClient
    trace_id: str | None


class FollowUpBlocked(Exception):
    def __init__(self, guardrail: str) -> None:
        super().__init__(guardrail)
        self.guardrail = guardrail


class WorkflowFailed(RuntimeError):
    pass


class GuardInput(Executor):
    def __init__(self, run: StartRun | None) -> None:
        super().__init__(id="guard_input")
        self._run = run

    @handler
    async def guard(self, batch_id: str, ctx: WorkflowContext[dict, dict]) -> None:
        assert self._run is not None
        try:
            masked = await guard_input(self._run.guards, self._run.request.notes)
        except GuardrailBlocked as blocked:
            await ctx.yield_output({"blocked": blocked.result.name})
            return
        await ctx.send_message({"batch_id": batch_id, "masked_notes": masked})


class Extract(Executor):
    def __init__(self, run: StartRun | None) -> None:
        super().__init__(id="extract")
        self._run = run

    @handler
    async def extract(self, message: dict, ctx: WorkflowContext[dict, dict]) -> None:
        run = self._run
        assert run is not None
        try:
            extraction = await extract(run.chat_client, run.guards, run.context, run.request, message["masked_notes"])
        except GuardrailBlocked as blocked:
            await ctx.yield_output({"blocked": blocked.result.name})
            return
        await ctx.send_message({"batch_id": message["batch_id"], "extraction": extraction.model_dump(mode="json")})


class Normalise(Executor):
    def __init__(self, run: StartRun | None) -> None:
        super().__init__(id="normalise")
        self._run = run

    @handler
    async def normalise(self, message: dict, ctx: WorkflowContext[dict]) -> None:
        run = self._run
        assert run is not None
        drafts = normalise(FollowUpExtraction.model_validate(message["extraction"]), run.context, run.request)
        await ctx.send_message({"batch_id": message["batch_id"], "drafts": drafts.model_dump(mode="json")})


class AwaitDecision(Executor):
    """Stores the Drafts, then pauses for the owning RM (human in the loop)."""

    def __init__(self, databases: Databases, run: StartRun | None) -> None:
        super().__init__(id="await_decision")
        self._databases, self._run = databases, run

    @handler
    async def hold(self, message: dict, ctx: WorkflowContext[dict]) -> None:
        from app.schemas.followup import FollowUpDrafts

        run = self._run
        assert run is not None
        batch_id = uuid.UUID(message["batch_id"])
        drafts = FollowUpDrafts.model_validate(message["drafts"])
        await save_batch(self._databases, batch_id, drafts, owner_id=run.principal.user_id, trace_id=run.trace_id)
        await record_audit(
            self._databases, action="drafts_created", outcome="success", user_id=run.principal.user_id,
            target=f"batch:{batch_id}",
            detail={"customer_id": str(drafts.customer_id), "tasks": len(drafts.tasks)},
        )
        await ctx.request_info(DecisionRequest(batch_id=message["batch_id"]), Decision)

    @response_handler
    async def decided(self, original: DecisionRequest, decision: Decision, ctx: WorkflowContext[dict]) -> None:
        await ctx.send_message({"batch_id": original.batch_id, "approved": decision.approved, "decided_by": decision.decided_by})


async def commit_batch(databases: Databases, principal: Principal, batch_id: uuid.UUID | str) -> bool:
    """The Commit step's CRM write: the stored batch, as edited, in one transaction. Returns False
    when the batch was already in the CRM."""
    batch = await load_batch(databases, uuid.UUID(str(batch_id)))
    if batch is None:
        raise WorkflowFailed(f"no Drafts for batch {batch_id}")
    [report] = batch.of_kind("call_report")
    [email] = batch.of_kind("email")
    r = report.payload
    return await CrmAdapter(databases).commit_followup(principal, FollowUpCommit(
        batch_id=batch.batch_id, owner_id=batch.owner_id, customer_id=batch.customer_id,
        meeting_date=r["meeting_date"], summary=r["summary"], needs=r["customer_needs"],
        opportunities=r["sales_opportunities"], risks=r["risks"],
        tasks=[(t.payload["description"], t.payload["due_date"]) for t in batch.of_kind("task")],
        email_contact_id=email.payload["to_contact_id"], email_subject=email.payload["subject"],
        email_body=email.payload["body"], approved_at=datetime.now(UTC),
    ))


class Commit(Executor):
    def __init__(self, databases: Databases, decider: Principal | None) -> None:
        super().__init__(id="commit")
        self._databases, self._decider = databases, decider

    @handler
    async def commit(self, decision: dict, ctx: WorkflowContext[None, dict]) -> None:
        assert self._decider is not None
        batch_id = uuid.UUID(decision["batch_id"])
        written = await commit_batch(self._databases, self._decider, batch_id)
        await mark_decided(self._databases, batch_id, "approved", self._decider.user_id)
        await record_audit(
            self._databases, action="drafts_approved", outcome="success", user_id=self._decider.user_id,
            target=f"batch:{batch_id}", detail={"crm_written": written},
        )
        await ctx.yield_output({"status": "approved"})


class Discard(Executor):
    def __init__(self, databases: Databases, decider: Principal | None) -> None:
        super().__init__(id="discard")
        self._databases, self._decider = databases, decider

    @handler
    async def discard(self, decision: dict, ctx: WorkflowContext[None, dict]) -> None:
        assert self._decider is not None
        batch_id = uuid.UUID(decision["batch_id"])
        await mark_decided(self._databases, batch_id, "rejected", self._decider.user_id)
        await record_audit(
            self._databases, action="drafts_rejected", outcome="success", user_id=self._decider.user_id,
            target=f"batch:{batch_id}",
        )
        await ctx.yield_output({"status": "rejected"})


def build_workflow(databases: Databases, batch_id: uuid.UUID, *, run: StartRun | None = None, decider: Principal | None = None):
    guard, ext, norm = GuardInput(run), Extract(run), Normalise(run)
    wait, commit, discard = AwaitDecision(databases, run), Commit(databases, decider), Discard(databases, decider)
    return (
        WorkflowBuilder(name=WORKFLOW_NAME, start_executor=guard, checkpoint_storage=PostgresCheckpointStorage(databases, batch_id))
        .add_edge(guard, ext)
        .add_edge(ext, norm)
        .add_edge(norm, wait)
        .add_edge(wait, commit, condition=lambda m: bool(m.get("approved")))
        .add_edge(wait, discard, condition=lambda m: not m.get("approved"))
        .build()
    )


def _raise_if_failed(result: Any) -> None:
    if result.get_final_state() == WorkflowRunState.FAILED:
        errors = [getattr(e, "details", None) or getattr(e, "data", None) for e in result if "fail" in str(e.type).lower()]
        raise WorkflowFailed(f"the follow-up workflow failed: {errors}")


async def start_followup(
    databases: Databases, settings: Settings, chat_client: BaseChatClient, principal: Principal,
    request: FollowUpRequest, context: FollowUpContext, trace_id: str | None,
) -> uuid.UUID:
    """Run to the pause; the Drafts are stored. Raises FollowUpBlocked if a guardrail blocks."""
    batch_id = uuid.uuid4()
    run = StartRun(principal, request, context, GuardrailPipeline(databases, settings, principal.user_id), chat_client, trace_id)
    result = await build_workflow(databases, batch_id, run=run).run(str(batch_id))
    _raise_if_failed(result)
    if blocked := [o for o in result.get_outputs() if isinstance(o, dict) and "blocked" in o]:
        raise FollowUpBlocked(blocked[0]["blocked"])
    if result.get_final_state() != WorkflowRunState.IDLE_WITH_PENDING_REQUESTS:
        raise WorkflowFailed(f"the follow-up workflow didn't pause for a decision: {result.get_final_state()}")
    return batch_id


async def resume_with_decision(databases: Databases, decider: Principal, batch_id: uuid.UUID, approved: bool) -> str:
    """Restore the run from its latest checkpoint and answer its pending request."""
    storage = PostgresCheckpointStorage(databases, batch_id)
    checkpoint = await storage.get_latest(workflow_name=WORKFLOW_NAME)
    if checkpoint is None or not checkpoint.pending_request_info_events:
        raise WorkflowFailed(f"batch {batch_id} has no paused run to resume")
    workflow = build_workflow(databases, batch_id, decider=decider)
    answer = Decision(approved=approved, decided_by=str(decider.user_id))
    result = await workflow.run(
        checkpoint_id=checkpoint.checkpoint_id, responses={rid: answer for rid in checkpoint.pending_request_info_events}
    )
    _raise_if_failed(result)
    [outcome] = [o for o in result.get_outputs() if isinstance(o, dict)]
    return outcome["status"]
