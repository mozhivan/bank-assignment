"""MAF checkpoint storage over `assistant.workflow_checkpoints` (FR-036, plan §5.5), one storage
per Follow-up run: a run's checkpoints are the rows with its `run_id`, so a decision resumes
exactly its own run in any process. Implements MAF's `CheckpointStorage` protocol
(docs/research/maf-python-api.md); values are encoded as MAF's own file storage encodes them."""

from __future__ import annotations

import uuid

from agent_framework import WorkflowCheckpoint
from agent_framework._workflows._checkpoint_encoding import decode_checkpoint_value, encode_checkpoint_value
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from app.db.engines import Databases
from app.db.models.assistant import WorkflowCheckpoint as CheckpointRow


class PostgresCheckpointStorage:
    def __init__(self, databases: Databases, run_id: uuid.UUID) -> None:
        self._sessions = databases.session_factories["assistant"]
        self.run_id = run_id

    async def save(self, checkpoint: WorkflowCheckpoint) -> str:
        data = encode_checkpoint_value(checkpoint.to_dict())
        async with self._sessions() as db, db.begin():
            await db.execute(
                insert(CheckpointRow)
                .values(checkpoint_id=checkpoint.checkpoint_id, run_id=self.run_id, workflow_name=checkpoint.workflow_name, data=data)
                .on_conflict_do_update(index_elements=[CheckpointRow.checkpoint_id], set_={"data": data})
            )
        return checkpoint.checkpoint_id

    @staticmethod
    def _decode(data: dict) -> WorkflowCheckpoint:
        return WorkflowCheckpoint.from_dict(decode_checkpoint_value(data))

    async def load(self, checkpoint_id: str) -> WorkflowCheckpoint:
        async with self._sessions() as db:
            data = (
                await db.execute(
                    select(CheckpointRow.data).where(CheckpointRow.checkpoint_id == checkpoint_id, CheckpointRow.run_id == self.run_id)
                )
            ).scalar_one_or_none()
        if data is None:
            raise KeyError(checkpoint_id)
        return self._decode(data)

    async def list_checkpoints(self, *, workflow_name: str) -> list[WorkflowCheckpoint]:
        async with self._sessions() as db:
            rows = await db.execute(
                select(CheckpointRow.data)
                .where(CheckpointRow.workflow_name == workflow_name, CheckpointRow.run_id == self.run_id)
                .order_by(CheckpointRow.created_at, CheckpointRow.checkpoint_id)
            )
            return [self._decode(d) for (d,) in rows]

    async def delete(self, checkpoint_id: str) -> bool:
        async with self._sessions() as db, db.begin():
            result = await db.execute(
                delete(CheckpointRow).where(CheckpointRow.checkpoint_id == checkpoint_id, CheckpointRow.run_id == self.run_id)
            )
        return result.rowcount == 1

    async def get_latest(self, *, workflow_name: str) -> WorkflowCheckpoint | None:
        checkpoints = await self.list_checkpoints(workflow_name=workflow_name)
        return checkpoints[-1] if checkpoints else None  # saved in order

    async def list_checkpoint_ids(self, *, workflow_name: str) -> list[str]:
        return [c.checkpoint_id for c in await self.list_checkpoints(workflow_name=workflow_name)]
