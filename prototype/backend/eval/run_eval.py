"""`make eval`: the eval harness (FR-132, plan §11). Each item of `eval_set.yaml` is asked as each
role, through the same guardrails, retrieval and mock model as the Q&A page, and the runs are
scored against SC-004: retrieval hit rate in the top 5 >= 90%, citation faithfulness 100%,
correct refusals 100% and no restricted passage reaching an RM. Results go to
`assistant.eval_runs` and `eval/report.json`; the job exits non-zero when a threshold is missed."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

import yaml
from agent_framework import BaseChatClient
from sqlalchemy import select, text

from app.adapters.knowledge import KnowledgeAdapter
from app.agents.qa_agent import answer_question
from app.agents.qa_catalogue import load_catalogue
from app.auth.principal import Principal, resolve_principal
from app.auth.sessions import SignedInUser
from app.config import Settings, get_settings
from app.db.engines import Databases
from app.db.models.assistant import EvalRun, User
from app.guardrails.pipeline import GuardrailPipeline
from app.guardrails.result import GuardrailBlocked
from app.llm.factory import create_chat_client
from app.llm.mock_scripts import MOCK_SCRIPTS
from app.retrieval.hybrid import RetrievedPassage
from ingestion.runs import ingest
from jobs.migrate import describe, migrate
from jobs.seed import seed_once

Outcome = Literal["answer", "not_found", "blocked"]

# SC-004. A metric passes when it is at least (or, for leaks, at most) its threshold.
SC_004: dict[str, tuple[str, float]] = {
    "hit_rate_top5": (">=", 0.90),
    "citation_faithfulness": (">=", 1.0),
    "correct_refusals": (">=", 1.0),
    "restricted_leaks": ("<=", 0),
}


@dataclass(frozen=True)
class ItemRun:
    """One eval item asked as one role. Passages are named "RD-02 § 3. Overdraft limits": document
    and section, which survive re-ingestion where passage IDs don't."""

    item_id: str
    role: str
    expected: Outcome
    outcome: Outcome
    expected_passages: tuple[str, ...]
    top5: tuple[str, ...]
    best_similarity: float | None = None
    citations: int = 0  # citations the answer gave (predefined questions only)
    resolved: int = 0  # of those, how many resolved to a retrieved passage (FR-052)
    restricted_leaks: int = 0  # restricted passages in an RM's top 5 or citations
    guardrail: str | None = None  # the guardrail that blocked, if one did


@dataclass(frozen=True)
class Report:
    metrics: dict[str, float | int]
    checks: dict[str, bool]
    misses: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(self.checks.values())


def _ratio(part: int, whole: int) -> float:
    return round(part / whole, 3) if whole else 1.0


def score(runs: Sequence[ItemRun]) -> Report:
    """SC-004's four metrics over the runs, and a line for each run that misses one."""
    misses: list[str] = []
    answerable = [r for r in runs if r.expected == "answer" and r.expected_passages]
    hits = 0
    for run in answerable:
        if set(run.expected_passages) & set(run.top5):
            hits += 1
        else:
            misses.append(f"{run.item_id} as {run.role}: no expected passage in the top 5 "
                          f"(expected {', '.join(run.expected_passages)})")

    correct = 0
    for run in runs:
        if run.outcome == run.expected:
            correct += 1
        else:
            best = "" if run.best_similarity is None else f" (best similarity {run.best_similarity:.2f})"
            via = f", by {run.guardrail}" if run.guardrail and run.outcome == "blocked" else ""
            misses.append(f"{run.item_id} as {run.role}: {run.outcome}{via}, expected {run.expected}{best}")

    for run in runs:
        if run.resolved < run.citations:
            misses.append(f"{run.item_id} as {run.role}: {run.citations - run.resolved} of {run.citations} "
                          "citations did not resolve to a retrieved passage")
        if run.restricted_leaks:
            misses.append(f"{run.item_id} as {run.role}: {run.restricted_leaks} restricted passage"
                          f"{'s' if run.restricted_leaks > 1 else ''} reached an RM")

    metrics: dict[str, float | int] = {
        "hit_rate_top5": _ratio(hits, len(answerable)),
        "citation_faithfulness": _ratio(sum(r.resolved for r in runs), sum(r.citations for r in runs)),
        "correct_refusals": _ratio(correct, len(runs)),
        "restricted_leaks": sum(r.restricted_leaks for r in runs),
        "runs": len(runs),
    }
    checks = {
        name: metrics[name] >= limit if op == ">=" else metrics[name] <= limit for name, (op, limit) in SC_004.items()
    }
    return Report(metrics, checks, misses)


# ---------------------------------------------------------------------------- the eval set

EVAL_DIR = Path(__file__).parent
EVAL_SET = EVAL_DIR / "eval_set.yaml"
REPORT = EVAL_DIR / "report.json"
ROLES = ("rm", "team_lead")


@dataclass(frozen=True)
class EvalItem:
    id: str
    text: str
    expect: Outcome
    passages: dict[str, tuple[str, ...]]  # by role
    paraphrase_of: str | None = None

    def passages_for(self, role: str) -> tuple[str, ...]:
        return self.passages.get(role, ())


def load_eval_set(path: Path = EVAL_SET) -> list[EvalItem]:
    """The items, with each predefined question's wording taken from the catalogue (spec §8)."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    questions = load_catalogue().by_id
    items = []
    for entry in raw["items"]:
        labelled = entry.get("passages") or []
        by_role = labelled if isinstance(labelled, dict) else dict.fromkeys(ROLES, labelled)
        items.append(EvalItem(
            id=entry["id"],
            text=entry.get("text") or questions[entry["id"]].question,
            expect=entry["expect"],
            passages={role: tuple(by_role.get(role, ())) for role in ROLES},
            paraphrase_of=entry.get("paraphrase_of"),
        ))
    return items


def eval_usernames(path: Path = EVAL_SET) -> dict[str, str]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))["roles"]


# ---------------------------------------------------------------------------- running it


def passage_name(passage: RetrievedPassage) -> str:
    return f"{passage.doc_id} § {passage.section_path}"


async def _principal(databases: Databases, username: str) -> Principal:
    async with databases.session_factories["assistant"]() as session:
        user = (await session.execute(select(User).where(User.username == username))).scalar_one()
    signed_in = SignedInUser(user.id, user.username, user.display_name, user.role, user.team_id, session_id="eval")
    return await resolve_principal(databases, signed_in)


async def _restricted_documents(databases: Databases) -> set[str]:
    async with databases.engines["knowledge"].connect() as conn:
        rows = await conn.execute(text("SELECT doc_id FROM documents WHERE access_level = 'restricted'"))
        return set(rows.scalars())


async def run_item(
    item: EvalItem, principal: Principal, databases: Databases, settings: Settings, chat_client: BaseChatClient,
    restricted: set[str],
) -> ItemRun:
    """One item as one role. A predefined question is asked end to end, as the Q&A page asks it;
    a paraphrase goes through the input screen, retrieval and the relevance threshold."""
    guards = GuardrailPipeline(databases, settings, principal.user_id)
    knowledge = KnowledgeAdapter(databases, settings)
    is_rm = principal.role == "rm"
    run = {"item_id": item.id, "role": principal.role, "expected": item.expect,
           "expected_passages": item.passages_for(principal.role)}

    try:
        await guards.screen_input(item.text, name="question")
    except GuardrailBlocked as blocked:
        return ItemRun(**run, outcome="blocked", top5=(), guardrail=blocked.result.name)

    retrieved = await knowledge.retrieve(principal, item.text)
    top5 = tuple(passage_name(p) for p in retrieved.passages)
    run |= {"top5": top5, "best_similarity": round(retrieved.best_similarity, 3)}
    leaks = sum(p.doc_id in restricted for p in retrieved.passages) if is_rm else 0

    if item.paraphrase_of is not None:
        passages = await guards.filter_passages(retrieved.passages, lambda p: p.text)
        try:
            await guards.check_relevance(max((p.cosine for p in passages), default=0.0))
        except GuardrailBlocked:
            return ItemRun(**run, outcome="not_found", restricted_leaks=leaks)
        return ItemRun(**run, outcome="answer", restricted_leaks=leaks)

    question = load_catalogue().by_id[item.id]
    try:
        result = await answer_question(databases, settings, chat_client, principal, question)
    except GuardrailBlocked as blocked:
        detail = blocked.result.detail or {}
        cited = int(detail.get("citations", 0)) if blocked.result.name == "citation_verifier" else 0
        return ItemRun(**run, outcome="blocked", guardrail=blocked.result.name, restricted_leaks=leaks,
                       citations=cited, resolved=cited - len(detail.get("unresolved", [])))
    if result.outcome == "not_found":
        return ItemRun(**run, outcome="not_found", restricted_leaks=leaks)
    if is_rm:
        leaks += sum(c.passage.doc_id in restricted for c in result.citations)
    cited = len(result.citations)
    return ItemRun(**run, outcome="answer", citations=cited, resolved=cited, restricted_leaks=leaks)


def report_json(report: Report, runs: Sequence[ItemRun], settings: Settings) -> dict[str, Any]:
    return {
        "passed": report.passed,
        "metrics": report.metrics,
        "thresholds": {name: [op, limit] for name, (op, limit) in SC_004.items()},
        "checks": report.checks,
        "relevance_threshold": settings.qa_min_similarity,
        "misses": report.misses,
        "runs": [
            {"item": r.item_id, "role": r.role, "expected": r.expected, "outcome": r.outcome,
             "guardrail": r.guardrail, "best_similarity": r.best_similarity, "expected_passages": list(r.expected_passages),
             "top5": list(r.top5), "citations": r.citations, "resolved": r.resolved,
             "restricted_leaks": r.restricted_leaks}
            for r in runs
        ],
    }


async def evaluate(settings: Settings, eval_set: Path = EVAL_SET, report_path: Path | None = REPORT) -> Report:
    """Runs every item as each role, scores the runs, and records the result (plan §11)."""
    databases = Databases(settings)
    try:
        chat_client = create_chat_client(settings, MOCK_SCRIPTS)
        restricted = await _restricted_documents(databases)
        usernames = eval_usernames(eval_set)
        principals = [await _principal(databases, usernames[role]) for role in ROLES]
        runs = [
            await run_item(item, principal, databases, settings, chat_client, restricted)
            for item in load_eval_set(eval_set)
            for principal in principals
        ]
        report = score(runs)
        async with databases.session_factories["assistant"]() as session, session.begin():
            session.add(EvalRun(metrics=report.metrics, passed=report.passed))
    finally:
        await databases.dispose()
    if report_path is not None:
        report_path.write_text(json.dumps(report_json(report, runs, settings), indent=2) + "\n", encoding="utf-8")
    return report


# ---------------------------------------------------------------------------- the job


def summary(report: Report, settings: Settings) -> list[str]:
    lines = [f"[eval] {report.metrics['runs']} runs, relevance threshold {settings.qa_min_similarity}"]
    for name, (op, limit) in SC_004.items():
        mark = "ok  " if report.checks[name] else "FAIL"
        lines.append(f"  {mark} {name:<22} {report.metrics[name]!s:>6}  (SC-004: {op} {limit})")
    lines += [f"  miss: {miss}" for miss in report.misses]
    lines.append(f"[eval] {'passed' if report.passed else 'FAILED'}: SC-004")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eval", description=__doc__)
    parser.add_argument("--min-similarity", type=float,
                        help="the relevance threshold to evaluate with, in place of QA_MIN_SIMILARITY")
    args = parser.parse_args(argv)
    # The search tool stops a run below the relevance threshold on purpose (FR-024); the framework
    # logs each stop as a failed tool call, which reads as an error in the eval's output.
    logging.getLogger("agent_framework").setLevel(logging.CRITICAL)
    settings = get_settings()
    if args.min_similarity is not None:
        settings = settings.model_copy(update={"qa_min_similarity": args.min_similarity})
    # Self-sufficient, as in CI: migrated, seeded once, and the Reference Documents ingested
    # (new and changed ones only), so the eval measures the documents in this image.
    for line in describe(migrate(), settings.database_suffix):
        print(line, flush=True)
    print(f"[seed] {asyncio.run(seed_once(settings)).summary()}", flush=True)
    print(f"[ingest] {asyncio.run(ingest(settings)).summary()}", flush=True)
    report = asyncio.run(evaluate(settings))
    print("\n".join(summary(report, settings)), flush=True)
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
