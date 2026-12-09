"""The mock model's task scripts (plan §5.6, FR-121), registered with the MockChatClient by task tag.

- `digest_narrative`: fills the templates in `scripts/digest/`, one per Alert Type plus a combiner,
  from the Alerts the Digest agent hands over in the request metadata. It only words them; the
  Alerts and their order come from the rules (ADR-0001).
- `qa`: first asks for the `search_reference_documents` tool with the question, then answers with
  the scripted sentences of `scripts/qa/PQ-xx.yaml` for the question and role, as a `QaAnswer`.
  It cites by document, section and quote; the guardrails resolve those against what was
  actually retrieved (FR-023).

- `followup_extract`: when the notes' hash (`metadata["notes_sha256"]`) is a sample's, that
  sample's scripted Drafts from `scripts/followup/MN-x.yaml`; otherwise the heuristic extractor
  (`llm/heuristics.py`) over the masked notes in the prompt (FR-032).
"""

from __future__ import annotations

import copy
import json
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from app.followup.prompt import notes_from_prompt
from app.followup.samples import sample_for_hash
from app.llm import heuristics
from app.llm.mock_client import MockReply, MockRequest, TaskScript

DIGEST_TEMPLATES = Path(__file__).with_name("scripts") / "digest"
QA_SCRIPTS = Path(__file__).with_name("scripts") / "qa"
TEMPLATE_OF = {
    "Overdraft Limit Breach": "overdraft_limit_breach.j2",
    "KYC Review Due": "kyc_review_due.j2",
    "Facility Expiry": "facility_expiry.j2",
    "Unusual Payment": "unusual_payment.j2",
    "Customer News": "customer_news.j2",
}
FACILITY_NAMES = {
    "overdraft": "overdraft",
    "working_capital": "working capital Facility",
    "trade_line": "trade finance Facility",
    "term_loan": "term loan",
}
REASON_SENTENCES = 2  # the top Alerts the reason speaks of; FR-014 allows 1 to 3 sentences
REASON_MAX_CHARS = 400  # DigestNarrative.reason
TALKING_POINTS = 3


def _ago(days: int) -> str:
    return {0: "today", 1: "yesterday"}.get(days, f"{days} days ago")


@cache
def _environment() -> Environment:
    env = Environment(loader=FileSystemLoader(DIGEST_TEMPLATES), undefined=StrictUndefined, autoescape=False)
    env.filters["aed"] = lambda x: f"{float(x):,.0f}"
    env.filters["pct"] = lambda x: f"{float(x):g}%"
    env.filters["ago"] = _ago
    env.filters["facility"] = lambda kind: FACILITY_NAMES.get(kind, kind.replace("_", " "))
    return env


def _render(alert: dict[str, Any], macro: str) -> str:
    module = _environment().get_template(TEMPLATE_OF[alert["alert_type"]]).module
    return str(getattr(module, macro)(alert)).strip()


def digest_narrative(request: MockRequest) -> MockReply:
    """`metadata["alerts"]`: the Customer's Alerts in score order, each with `alert_type`,
    `severity` and `figures`."""
    alerts: list[dict[str, Any]] = request.metadata["alerts"]
    sentences = [_render(a, "reason") for a in alerts[:REASON_SENTENCES]]
    combiner = _environment().get_template("narrative.j2")
    reason = combiner.render(sentences=sentences, more=len(alerts) - len(sentences)).strip()
    while len(reason) > REASON_MAX_CHARS and len(sentences) > 1:  # a long headline: speak of fewer
        sentences.pop()
        reason = combiner.render(sentences=sentences, more=len(alerts) - len(sentences)).strip()
    points = list(dict.fromkeys(_render(a, "point") for a in alerts))[:TALKING_POINTS]
    return MockReply.say(json.dumps({"reason": reason[:REASON_MAX_CHARS], "talking_points": points}))


@cache
def _qa_script(question_id: str) -> dict[str, Any]:
    return yaml.safe_load((QA_SCRIPTS / f"{question_id}.yaml").read_text(encoding="utf-8"))


def qa(request: MockRequest) -> MockReply:
    """`metadata`: `question_id` and `role` (`rm` or `team_lead`)."""
    if not request.tool_results:
        return MockReply.call("search_reference_documents", query=request.prompt)
    answers = _qa_script(request.metadata["question_id"]).get("answers", {})
    lines = answers.get(request.metadata.get("role")) or answers.get("rm")
    if not lines:
        return MockReply.say(json.dumps({"sentences": [], "refused": True}))
    markers: dict[tuple[str, str, str], int] = {}
    sentences = []
    for line in lines:
        cite = line["cite"]
        key = (cite["doc_id"], cite["section"], cite["quote"])
        markers.setdefault(key, len(markers) + 1)
        sentences.append({"text": line["text"], "citation_ids": [markers[key]]})
    citations = [{"id": n, "doc_id": d, "section": s, "quote": q} for (d, s, q), n in markers.items()]
    return MockReply.say(json.dumps({"sentences": sentences, "citations": citations}, ensure_ascii=False))


def followup_extract(request: MockRequest) -> MockReply:
    """`metadata`: `notes_sha256`, `meeting_date`, `customer_name`, `contact_name`, `rm_name`."""
    md = request.metadata
    sample = sample_for_hash(md["notes_sha256"])
    if sample is None:
        extraction = heuristics.extract(
            notes_from_prompt(request.prompt), customer_name=md["customer_name"], contact_name=md["contact_name"],
            rm_name=md["rm_name"], meeting_date=date.fromisoformat(md["meeting_date"]),
        )
    else:
        extraction = copy.deepcopy(sample.extraction)
        body = extraction["email"]["body"].rstrip()
        extraction["email"]["body"] = body.replace("{contact_name}", md["contact_name"]).replace("{rm_name}", md["rm_name"])
    return MockReply.say(json.dumps(extraction, ensure_ascii=False))


MOCK_SCRIPTS: dict[str, TaskScript] = {
    "digest_narrative": digest_narrative,
    "qa": qa,
    "followup_extract": followup_extract,
}
