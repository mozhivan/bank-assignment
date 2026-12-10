"""The Knowledge Base, read only (plan §7; FR-090, US-6): the Reference Documents with their
metadata and passage counts, and the latest ingestion runs. Ingestion itself is started only from
the command line (FR-084). A Restricted Document shows only its title to an RM (FR-004)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.adapters.knowledge import KnowledgeAdapter
from app.auth.dependencies import AppDatabases, AppSettings
from app.auth.principal import CurrentPrincipal
from app.schemas.api import IngestionRuns, KbDocuments

router = APIRouter(tags=["knowledge base"])


@router.get("/kb/documents", response_model=KbDocuments)
async def documents(principal: CurrentPrincipal, databases: AppDatabases, settings: AppSettings) -> dict[str, Any]:
    docs = await KnowledgeAdapter(databases, settings).documents(principal)
    return {"documents": [d.model_dump(mode="json") for d in docs]}


@router.get("/kb/ingestion-runs", response_model=IngestionRuns)
async def ingestion_runs(_: CurrentPrincipal, databases: AppDatabases, settings: AppSettings) -> dict[str, Any]:
    """The latest runs, newest first, with their duration and counts (AS-6.3)."""
    runs = await KnowledgeAdapter(databases, settings).ingestion_runs()
    return {
        "runs": [
            {
                **r.model_dump(mode="json"),
                "duration_s": round((r.finished_at - r.started_at).total_seconds(), 1) if r.finished_at else None,
            }
            for r in runs
        ]
    }
