"""Post-Meeting Follow-up inputs (plan §7; FR-031, FR-032): turning an uploaded transcript into
editable notes, and the sample Meeting Notes the UI offers. Starting a Follow-up (`POST /followup`)
comes with the workflow in T-044."""

from __future__ import annotations

from pathlib import PurePath
from typing import Any

from fastapi import APIRouter, UploadFile

from app.auth.principal import CurrentPrincipal
from app.errors import ApiError
from app.followup.samples import load_samples
from app.followup.transcripts import vtt_to_text

router = APIRouter(tags=["followup"])

MAX_UPLOAD_BYTES = 800 * 1024  # FR-031: at most 800 KB
UPLOAD_SUFFIXES = {".txt", ".vtt"}


@router.post("/followup/upload")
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


@router.get("/followup/samples")
async def samples(_: CurrentPrincipal) -> dict[str, Any]:
    """The three sample Meeting Notes (spec §9); submitted unchanged, they get their scripted Drafts."""
    return {
        "samples": [{"id": s.id, "title": s.title, "profile": s.profile, "notes": s.notes} for s in load_samples().values()]
    }
