"""The startup reconciler (plan §5.7, FR-042): a batch whose Call Report, Tasks and email reached
the CRM but whose Drafts are still pending (the process stopped between the two steps of the
commit) is finished by marking its Drafts approved, as approved by their owner at the time the
CRM recorded. It never writes to the CRM."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime

from app.adapters.crm import CrmAdapter
from app.audit.writer import record_audit
from app.db.engines import Databases
from app.followup.drafts import load_batch, mark_decided, pending_batch_ids

log = logging.getLogger(__name__)


async def finish_committed(databases: Databases, batch_id: uuid.UUID, approved_at: datetime) -> bool:
    """Mark a batch the CRM already holds as approved by its owner. False if nothing was pending."""
    batch = await load_batch(databases, batch_id)
    if batch is None or not await mark_decided(databases, batch_id, "approved", batch.owner_id, approved_at):
        return False
    await record_audit(
        databases, action="drafts_approved", outcome="success", user_id=batch.owner_id,
        target=f"batch:{batch_id}", detail={"reconciled": True},
    )
    log.warning("finished half-done follow-up batch %s", batch_id)
    return True


async def reconcile_batches(databases: Databases) -> list[str]:
    """Returns the batches it finished."""
    committed = await CrmAdapter(databases).committed_batches(await pending_batch_ids(databases))
    return [
        str(batch_id)
        for batch_id, approved_at in sorted(committed.items(), key=lambda kv: kv[1])
        if await finish_committed(databases, batch_id, approved_at)
    ]
