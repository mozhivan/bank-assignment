"""Post-Meeting Follow-up (plan §5.5, §7; FR-030 to FR-036): starting a run, which stops at the
RM's decision with its Drafts stored; turning an uploaded transcript into editable notes; and the
sample Meeting Notes the UI offers."""

from __future__ import annotations

from datetime import date
from pathlib import PurePath
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, UploadFile

from app.agents.followup_extract import prepare
from app.agents.followup_workflow import FollowUpBlocked, start_followup
from app.api.drafts import batch_view
from app.auth.dependencies import AppDatabases, AppSettings
from app.auth.principal import CurrentPrincipal
from app.clock import get_today
from app.followup.drafts import load_batch
from app.guardrails.access import refuse
from app.schemas.api import Batch, Samples, UploadedNotes
from app.schemas.followup import FollowUpRequest, FollowUpStart
from app.tracing.recorder import recording
from app.errors import ApiError
from app.followup.samples import load_samples
from app.followup.transcripts import vtt_to_text

router = APIRouter(tags=["followup"])

MAX_UPLOAD_BYTES = 800 * 1024  # FR-031: at most 800 KB
UPLOAD_SUFFIXES = {".txt", ".vtt"}


@router.post("/followup", status_code=201, response_model=Batch)
async def start(
    body: FollowUpStart,
    request: Request,
    principal: CurrentPrincipal,
    databases: AppDatabases,
    settings: AppSettings,
    today: Annotated[date, Depends(get_today)],
) -> dict[str, Any]:
    """Drafts for one meeting, stored and waiting for the RM's decision (FR-040). Only an RM
    starts one, for a Customer in their Portfolio and its Contacts (FR-030)."""
    if principal.role != "rm":
        raise await refuse(databases, principal, f"customer:{body.customer_id}", "followup")
    followup = FollowUpRequest(
        customer_id=body.customer_id, contact_ids=body.contact_ids, meeting_date=body.meeting_date or today, notes=body.notes
    )
    context = await prepare(databases, principal, followup)
    async with recording(databases, kind="followup", user_id=principal.user_id) as recorder:
        try:
            batch_id = await start_followup(
                databases, settings, request.app.state.chat_client, principal, followup, context, recorder.trace_id
            )
        except FollowUpBlocked as blocked:
            raise ApiError(
                422, "guardrail_blocked",
                "The notes couldn't be processed because they contain an instruction to the assistant."
                if blocked.guardrail == "injection_screen" else "The Drafts didn't pass the assistant's checks.",
            ) from None
    batch = await load_batch(databases, batch_id)
    assert batch is not None
    return await batch_view(databases, principal, batch)


@router.post("/followup/upload", response_model=UploadedNotes)
async def upload_transcript(file: UploadFile, _: CurrentPrincipal) -> dict[str, Any]:
    """A `.txt` or `.vtt` file as plain notes, for the RM to check and edit before submitting.
    Nothing is stored."""
    suffix = PurePath(file.filename or "").suffix.lower()
    if suffix not in UPLOAD_SUFFIXES:
        raise ApiError(415, "unsupported_file", "Upload a .txt or .vtt file.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise ApiError(413, "file_too_large", "The file is larger than 800 KB.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ApiError(400, "bad_request", "The file must be UTF-8 text.") from None
    notes = (vtt_to_text(text) if suffix == ".vtt" else text).strip()
    if not notes:
        raise ApiError(400, "bad_request", "The file has no text.")
    return {"filename": file.filename, "format": suffix.lstrip("."), "notes": notes}


@router.get("/followup/samples", response_model=Samples)
async def samples(_: CurrentPrincipal) -> dict[str, Any]:
    """The three sample Meeting Notes (spec §9); submitted unchanged, they get their scripted Drafts."""
    return {
        "samples": [{"id": s.id, "title": s.title, "profile": s.profile, "notes": s.notes} for s in load_samples().values()]
    }
