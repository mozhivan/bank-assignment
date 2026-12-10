"""GET /api/outbox: approved Follow-up emails (FR-045). Nothing is ever sent."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter

from app.access.policy import AccessPolicy
from app.adapters.crm import CrmAdapter
from app.auth.dependencies import AppDatabases
from app.auth.principal import CurrentPrincipal
from app.schemas.api import Outbox

router = APIRouter(tags=["outbox"])


@router.get("/outbox", response_model=Outbox)
async def outbox(principal: CurrentPrincipal, databases: AppDatabases, rm_id: uuid.UUID | None = None) -> dict[str, Any]:
    """An RM's own outbox; a Team Lead's view of one RM's, or the team's."""
    emails = await CrmAdapter(databases).outbox(principal, AccessPolicy.owners_in_view(principal, rm_id))
    return {
        "emails": [
            {
                "id": str(e.id), "batch_id": str(e.batch_id), "rm_id": str(e.rm_id), "customer_id": str(e.customer_id),
                "to_name": e.to_name, "to_email": e.to_email, "subject": e.subject, "body": e.body,
                "approved_at": e.approved_at.isoformat(),
            }
            for e in emails
        ]
    }
