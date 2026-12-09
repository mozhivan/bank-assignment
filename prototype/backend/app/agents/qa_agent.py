"""Policy & Product Q&A for one predefined question (plan §5.4, FR-022 to FR-026), in the order
FR-022 gives: input guardrails, then the Q&A agent, whose `search_reference_documents` tool runs
the hybrid retrieval and the relevance threshold, then the answer, its schema check and citation
verification. Nothing reaches the user until all of them have passed (AS-3.8).

- The question is screened before any model call; an injection is blocked there (AS-3.5).
- Below the relevance threshold the search tool stops the run, so no answer is generated and the
  user gets "not found in CBD policy" with the policy owner to ask (FR-024, AS-3.4).
- Each citation must resolve to a passage this request retrieved (FR-052), and every sentence of
  an answer must cite one (AS-3.2).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Annotated, Literal

from agent_framework import BaseChatClient, tool
from agent_framework._middleware import MiddlewareFailure
from pydantic import Field

from app.adapters.knowledge import KnowledgeAdapter
from app.agents.qa_catalogue import Question
from app.agents.runner import build_agent, run_structured
from app.config import Settings
from app.db.engines import Databases
from app.guardrails.citations import Citation
from app.guardrails.pipeline import GuardrailPipeline
from app.guardrails.result import GuardrailBlocked, GuardResult
from app.retrieval.hybrid import RetrievedPassage
from app.schemas.llm import QaAnswer

if TYPE_CHECKING:
    from app.auth.principal import Principal

QA_INSTRUCTIONS = (
    "You answer a Relationship Manager's question about CBD policy and products. First call "
    "`search_reference_documents` with the question. Answer only from the passages it returns, in at most "
    "four short sentences. Every sentence must cite the passage it comes from by document, section and an "
    "exact quote. If the passages don't answer the question, set `refused` to true and write nothing else."
)
SEARCH_TOOL = "search_reference_documents"


class SearchStopped(MiddlewareFailure):
    """Raised by the search tool when a guardrail stops the run. A MiddlewareFailure, so the agent
    loop aborts instead of handing the model an error to write around."""

    def __init__(self, blocked: GuardrailBlocked) -> None:
        super().__init__(f"stopped by {blocked.result.name}")
        self.blocked = blocked


@dataclass(frozen=True)
class AnswerCitation:
    marker: int
    passage: RetrievedPassage
    quote: str


@dataclass(frozen=True)
class QaResult:
    outcome: Literal["answered", "not_found"]
    text: str
    citations: list[AnswerCitation] = field(default_factory=list)


def not_found_text(question: Question) -> str:
    return (
        "Not found in CBD policy: no Reference Document covers this question, so there is no answer to give. "
        f"Please contact the policy owner, {question.policy_owner}."
    )


def with_markers(text: str, markers: list[int]) -> str:
    """`[1]` (or `[1][2]`) before the sentence's closing punctuation."""
    refs = "".join(f"[{m}]" for m in markers)
    body, end = re.match(r"(.*?)([.!?]*)$", text.strip(), re.S).groups()  # type: ignore[union-attr]
    return f"{body} {refs}{end}"


def coverage(answer: QaAnswer) -> GuardResult:
    """Output check: an answer has sentences, and every one of them cites (AS-3.2)."""
    uncited = [i for i, s in enumerate(answer.sentences) if not s.citation_ids]
    ok = bool(answer.sentences) and not uncited
    return GuardResult("citation_coverage", passed=ok, blocked=not ok,
                       detail={"sentences": len(answer.sentences), "uncited": uncited})


async def answer_question(
    databases: Databases, settings: Settings, chat_client: BaseChatClient, principal: Principal, question: Question
) -> QaResult:
    """Raises GuardrailBlocked when a guardrail blocks the question or the answer."""
    guards = GuardrailPipeline(databases, settings, principal.user_id)
    asked = await guards.screen_input(question.question, name="question")
    knowledge = KnowledgeAdapter(databases, settings)
    retrieved: list[RetrievedPassage] = []

    @tool(name=SEARCH_TOOL, description="Search the CBD Reference Documents you may see for passages relevant to a question.")
    async def search_reference_documents(
        query: Annotated[str, Field(description="The question, or the words to search for.")],
    ) -> str:
        result = await knowledge.retrieve(principal, query)
        passages = await guards.filter_passages(result.passages, lambda p: p.text)
        try:
            await guards.check_relevance(max((p.cosine for p in passages), default=0.0))
        except GuardrailBlocked as blocked:
            raise SearchStopped(blocked) from blocked
        retrieved.extend(passages)
        found = [
            {"doc_id": p.doc_id, "title": p.title, "version": p.version, "section": p.section_path, "text": p.text}
            for p in passages
        ]
        return await guards.mask(json.dumps(found, ensure_ascii=False))

    agent = build_agent(chat_client, name="qa", instructions=QA_INSTRUCTIONS, tools=[search_reference_documents])
    try:
        answer = await run_structured(
            agent, asked, QaAnswer, guards, metadata={"task": "qa", "question_id": question.id, "role": principal.role}
        )
    except SearchStopped as stopped:
        if stopped.blocked.result.name == guards.threshold.name:
            return QaResult("not_found", not_found_text(question))
        raise stopped.blocked from None
    if answer.refused:
        return QaResult("not_found", not_found_text(question))

    await guards.enforce(coverage(answer))
    citations = [Citation(c.doc_id, guards.restore(c.section), guards.restore(c.quote)) for c in answer.citations]
    ids = await guards.verify_citations(citations, retrieved)
    by_id = {p.passage_id: p for p in retrieved}
    resolved = [
        AnswerCitation(marker=c.id, passage=by_id[pid], quote=cite.quote)
        for c, cite, pid in zip(answer.citations, citations, ids, strict=True)
    ]
    text = " ".join(with_markers(guards.restore(s.text), s.citation_ids) for s in answer.sentences)
    return QaResult("answered", text, resolved)
