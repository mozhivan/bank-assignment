"""Policy & Product Q&A (plan §5.4, §7; US-3): the catalogue, asking a predefined question as
server-sent events, and opening a cited passage.

`POST /qa/ask` streams `token` events (the verified answer, word by word), then `citations`
(`outcome` and the resolved passages) and `followups`; or a single `error` event when a guardrail
blocks the question or the answer. A `trace` event always comes last. The answer is checked in
full before its first token is sent, so an answer that fails a check is never shown (AS-3.8).
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict
from pydantic.json_schema import models_json_schema

from app.adapters.knowledge import KnowledgeAdapter
from app.agents.qa_agent import QaResult, answer_question
from app.agents.qa_catalogue import Question, load_catalogue
from app.audit.writer import record_audit
from app.auth.dependencies import AppDatabases, AppSettings
from app.auth.principal import CurrentPrincipal
from app.errors import ApiError
from app.guardrails.result import GuardrailBlocked
from app.schemas.api import (
    QA_EVENTS, Catalogue, Citation, CitationsEvent, ErrorEvent, FollowupQuestion, FollowupsEvent, Passage,
    TokenEvent, TraceEvent,
)
from app.tracing.recorder import recording

router = APIRouter(tags=["qa"])
log = logging.getLogger(__name__)

BLOCKED_MESSAGES = {
    "injection_screen": "I can't help with that request. Please choose one of the predefined questions.",
    "citation_verifier": "The answer couldn't be checked against its sources, so it isn't shown.",
}
BLOCKED_DEFAULT = "The answer didn't pass the assistant's checks, so it isn't shown."


class AskRequest(BaseModel):
    """Only a catalogue ID; there is no free-text question (FR-021)."""

    model_config = ConfigDict(extra="forbid")
    question_id: str


@router.get("/qa/questions", response_model=Catalogue)
async def questions(_: CurrentPrincipal) -> dict[str, Any]:
    return {
        "topics": [
            {
                "topic": t.topic,
                "topic_ar": t.topic_ar,
                "questions": [
                    {"id": q.id, "question": q.question, "label_ar": q.label_ar, "followups": list(q.followups)}
                    for q in t.questions
                ],
            }
            for t in load_catalogue().topics
        ]
    }


def _sse(event: BaseModel) -> str:
    name = next(k for k, model in QA_EVENTS.items() if isinstance(event, model))
    return f"event: {name}\ndata: {json.dumps(event.model_dump(mode='json'), ensure_ascii=False)}\n\n"


def qa_event_schemas() -> dict[str, Any]:
    """The stream's event payloads as OpenAPI component schemas, plus `QaEvent`, one of them.
    `install_openapi` adds them, since OpenAPI can't describe the stream itself."""
    _, top = models_json_schema(
        [(model, "serialization") for model in QA_EVENTS.values()], ref_template="#/components/schemas/{model}"
    )
    schemas: dict[str, Any] = top["$defs"]
    schemas["QaEvent"] = {
        "description": "One event of `POST /api/qa/ask`, by its `event:` name: "
        + ", ".join(f"`{name}` → {model.__name__}" for name, model in QA_EVENTS.items()) + ".",
        "oneOf": [{"$ref": f"#/components/schemas/{model.__name__}"} for model in QA_EVENTS.values()],
    }
    return schemas


def _answer_events(result: QaResult, question: Question) -> list[str]:
    by_id = load_catalogue().by_id
    events = [_sse(TokenEvent(text=t)) for t in re.findall(r"\s*\S+\s*", result.text)]
    events.append(_sse(CitationsEvent(
        outcome=result.outcome,
        citations=[
            Citation(
                marker=c.marker, passage_id=c.passage.passage_id, doc_id=c.passage.doc_id, title=c.passage.title,
                section=c.passage.section_path, version=c.passage.version,
                effective_date=c.passage.effective_date, quote=c.quote,
            )
            for c in result.citations
        ],
    )))
    followups = question.followups if result.outcome == "answered" else ()
    events.append(_sse(FollowupsEvent(questions=[FollowupQuestion(id=f, question=by_id[f].question) for f in followups])))
    return events


@router.post(
    "/qa/ask",
    response_class=StreamingResponse,
    responses={200: {
        "description": "Server-sent events: `token`s, then `citations` and `followups`, or one `error`; `trace` comes last.",
        "content": {"text/event-stream": {"schema": {"$ref": "#/components/schemas/QaEvent"}}},
    }},
)
async def ask(
    body: AskRequest, request: Request, principal: CurrentPrincipal, databases: AppDatabases, settings: AppSettings
) -> StreamingResponse:
    question = load_catalogue().by_id.get(body.question_id)
    if question is None:
        raise ApiError(404, "not_found", "There is no such question.")
    chat_client = request.app.state.chat_client

    async def events() -> AsyncIterator[str]:
        async with recording(databases, kind="qa", user_id=principal.user_id) as recorder:
            try:
                result = await answer_question(databases, settings, chat_client, principal, question)
                outcome, sent = result.outcome, _answer_events(result, question)
            except GuardrailBlocked as blocked:
                name = blocked.result.name
                outcome = "blocked"
                sent = [_sse(ErrorEvent(
                    code="guardrail_blocked", guardrail=name, message=BLOCKED_MESSAGES.get(name, BLOCKED_DEFAULT),
                ))]
            except Exception:
                log.exception("Q&A failed for %s", question.id)
                outcome = "error"
                sent = [_sse(ErrorEvent(code="internal", message="Something went wrong. Please try again."))]
            await record_audit(
                databases, action="question_asked", outcome=outcome, user_id=principal.user_id,
                target=f"question:{question.id}",
            )
        for event in sent:
            yield event
        yield _sse(TraceEvent(trace_id=recorder.trace_id))

    return StreamingResponse(
        events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


@router.get("/qa/passages/{passage_id}", response_model=Passage)
async def passage(
    passage_id: uuid.UUID, principal: CurrentPrincipal, databases: AppDatabases, settings: AppSettings
) -> dict[str, Any]:
    """A cited passage with its document's title, version and effective date (AS-3.2). Passages
    of documents the user may not see are refused (FR-004); quarantined ones are never shown."""
    p = await KnowledgeAdapter(databases, settings).passage(principal, passage_id)
    if p.quarantined:
        raise ApiError(404, "not_found", "There is no such passage.")
    return {
        "passage_id": str(p.id), "doc_id": p.doc_id, "title": p.title, "version": p.version,
        "effective_date": p.effective_date.isoformat(), "status": p.status, "section": p.section_path, "text": p.text,
    }
