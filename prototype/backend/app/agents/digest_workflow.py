"""The Daily Digest as a MAF workflow (plan §5.3, FR-014, ADR-0001):

1. `DetectAlerts` loads the Portfolio through the adapters, runs the rules, scores and ranks,
   recording each Alert's rule result and each Customer's score calculation in the trace.
2. `WriteReasons` asks the Digest agent for each ranked Customer's reason and talking points,
   validated as `DigestNarrative`. It passes the Alerts and the order through unchanged and
   never reads either from the model's output (AS-2.4). An invalid narrative is dropped, never
   shown in part; the entry keeps its Alerts.

Narratives are written concurrently; every step is tagged with its Customer, so each entry's
steps can be read on their own in the shared trace.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Any

from agent_framework import Agent, BaseChatClient, Executor, WorkflowBuilder, WorkflowContext, handler

from app.agents.runner import build_agent, run_structured
from app.alerts.data import load_portfolio_data
from app.alerts.rules import Rules, detect_alerts
from app.alerts.scoring import RankedCustomer, rank_customers
from app.config import Settings
from app.db.engines import Databases
from app.guardrails.pipeline import GuardrailPipeline
from app.guardrails.result import GuardrailBlocked
from app.schemas.llm import DigestNarrative
from app.tracing.recorder import current_recorder, scope

if TYPE_CHECKING:
    from app.auth.principal import Principal

DIGEST_INSTRUCTIONS = (
    "You write the 'why call today' note for one Customer in a Relationship Manager's Daily Digest. "
    "Use only the Alerts and profile given. Return JSON with `reason` (1 to 3 sentences, at most 400 "
    "characters) and `talking_points` (1 to 3 short items). Do not add, remove or reorder Alerts, and "
    "do not rank the Customer."
)


@dataclass(frozen=True)
class DigestRequest:
    rm_id: uuid.UUID


@dataclass(frozen=True)
class RankedPortfolio:
    ranked: list[RankedCustomer]
    portfolio_count: int


@dataclass(frozen=True)
class DigestEntry:
    customer: RankedCustomer
    narrative: DigestNarrative | None  # None when the model's output was blocked


@dataclass(frozen=True)
class DigestBuild:
    entries: list[DigestEntry]
    portfolio_count: int


def alert_view(scored: Any) -> dict[str, Any]:
    a = scored.alert
    return {
        "alert_type": a.alert_type.value, "severity": a.severity.value, "urgency": a.urgency.value,
        "figures": a.figures, "rule": a.rule,
        "severity_weight": scored.severity_weight, "urgency_factor": scored.urgency_factor,
        "exposure_factor": scored.exposure_factor, "score": scored.score,
    }


class DetectAlerts(Executor):
    def __init__(self, databases: Databases, principal: Principal, as_of: date, rules: Rules) -> None:
        super().__init__(id="detect_alerts")
        self._databases, self._principal, self._as_of, self._rules = databases, principal, as_of, rules

    @handler
    async def detect(self, request: DigestRequest, ctx: WorkflowContext[RankedPortfolio]) -> None:
        portfolio = await load_portfolio_data(self._databases, self._principal, self._as_of, self._rules, request.rm_id)
        found = [(data, detect_alerts(data, self._as_of, self._rules)) for data in portfolio]
        ranked = rank_customers(found, self._rules)
        if recorder := current_recorder():
            for customer in ranked:
                with scope(customer_id=customer.customer_id, customer_code=customer.code):
                    for scored in customer.alerts:
                        a = scored.alert
                        recorder.add(
                            "rule", a.rule.split(":")[0], input_summary=customer.trade_name,
                            output_summary=f"{a.alert_type.value} ({a.severity.value}): {a.rule.split(': ', 1)[-1]}",
                            passed=True, detail={"alert_type": a.alert_type.value, "figures": a.figures},
                        )
                    recorder.add(
                        "rule", "priority_score", input_summary=customer.trade_name,
                        output_summary=" + ".join(
                            f"{s.severity_weight} × {s.urgency_factor} × {s.exposure_factor:.3f}" for s in customer.alerts
                        ) + f" = {customer.priority_score:.3f}",
                        detail={
                            "priority_score": customer.priority_score,
                            "exposure_aed": customer.exposure_aed,
                            "alerts": [alert_view(s) for s in customer.alerts],
                        },
                    )
        await ctx.send_message(RankedPortfolio(ranked=ranked, portfolio_count=len(portfolio)))


class WriteReasons(Executor):
    def __init__(self, agent: Agent, guards: GuardrailPipeline) -> None:
        super().__init__(id="write_reasons")
        self._agent, self._guards = agent, guards

    @handler
    async def write(self, portfolio: RankedPortfolio, ctx: WorkflowContext[None, DigestBuild]) -> None:
        narratives = await asyncio.gather(*(self._narrative(c) for c in portfolio.ranked))
        entries = [DigestEntry(c, n) for c, n in zip(portfolio.ranked, narratives, strict=True)]
        await ctx.yield_output(DigestBuild(entries=entries, portfolio_count=portfolio.portfolio_count))

    async def _narrative(self, customer: RankedCustomer) -> DigestNarrative | None:
        alerts = [
            {"alert_type": s.alert.alert_type.value, "severity": s.alert.severity.value, "figures": s.alert.figures}
            for s in customer.alerts
        ]
        prompt = f"Customer: {customer.trade_name} ({customer.code}).\nAlerts, highest score first:\n" + "\n".join(
            f"- {a['alert_type']} ({a['severity']}): {a['figures']}" for a in alerts
        )
        with scope(customer_id=customer.customer_id, customer_code=customer.code):
            try:
                narrative = await run_structured(
                    self._agent, prompt, DigestNarrative, self._guards,
                    metadata={"task": "digest_narrative", "customer_code": customer.code, "alerts": alerts},
                )
            except GuardrailBlocked:
                return None
        return DigestNarrative(
            reason=self._guards.restore(narrative.reason),
            talking_points=[self._guards.restore(p) for p in narrative.talking_points],
        )


async def run_digest(
    databases: Databases,
    settings: Settings,
    chat_client: BaseChatClient,
    principal: Principal,
    rm_id: uuid.UUID,
    as_of: date,
    rules: Rules,
) -> DigestBuild:
    """Run the workflow once, inside the caller's recorded trace."""
    agent = build_agent(chat_client, name="digest", instructions=DIGEST_INSTRUCTIONS)
    guards = GuardrailPipeline(databases, settings, principal.user_id)
    detect = DetectAlerts(databases, principal, as_of, rules)
    write = WriteReasons(agent, guards)
    workflow = WorkflowBuilder(name="daily_digest", start_executor=detect).add_edge(detect, write).build()
    result = await workflow.run(DigestRequest(rm_id=rm_id))
    [build] = result.get_outputs()
    return build
