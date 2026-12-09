"""Stage 8 and the driver: run every stage for each file and record the run (FR-080, FR-083,
FR-084). A file that fails is recorded with its reason and the rest carry on."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import DOCGEN_DIR, Settings
from app.db.models.knowledge import Document, IngestionItem, IngestionRun
from ingestion import index
from ingestion.chunk import chunk
from ingestion.discover import discover
from ingestion.embed import embed_chunks
from ingestion.parse import parse
from ingestion.scan import scan

SOURCE_DIR = DOCGEN_DIR / "output"


@dataclass
class RunReport:
    added: int = 0
    changed: int = 0
    unchanged: int = 0
    failed: int = 0
    quarantined: int = 0  # passages
    superseded: int = 0
    seconds: float = 0.0
    failures: list[tuple[str, str]] = field(default_factory=list)
    skipped: bool = False

    def summary(self) -> str:
        if self.skipped:
            return "skipped: the knowledge base already has documents (--if-empty)"
        text = (f"{self.added} added, {self.changed} changed, {self.unchanged} unchanged, {self.failed} failed; "
                f"{self.quarantined} passage(s) quarantined; {self.seconds:.1f}s")
        return text + "".join(f"\n  failed: {name}: {reason}" for name, reason in self.failures)


async def ingest(settings: Settings, source_dir: Path = SOURCE_DIR, *, if_empty: bool = False) -> RunReport:
    report = RunReport()
    started = time.monotonic()
    engine = create_async_engine(settings.database_url("knowledge", admin=True))
    try:
        async with engine.begin() as conn:
            if if_empty and await conn.scalar(select(func.count()).select_from(Document)):
                report.skipped = True
                return report
            run_id = await conn.scalar(IngestionRun.__table__.insert().returning(IngestionRun.id))

        for source in discover(source_dir):
            outcome, reason = "unchanged", None
            try:
                async with engine.begin() as conn:
                    if await index.is_unchanged(conn, source):
                        report.unchanged += 1
                    else:
                        parsed = parse(source)
                        chunks = scan(chunk(parsed.sections))
                        vectors = embed_chunks(parsed.meta, chunks, settings.embedding_model)
                        outcome = await index.index_document(conn, source, parsed.meta, chunks, vectors)
                        flagged = [c.quarantine_reason for c in chunks if c.quarantine_reason]
                        report.quarantined += len(flagged)
                        if flagged:
                            reason = f"{len(flagged)} passage(s) quarantined: {'; '.join(flagged)}"
                        setattr(report, outcome, getattr(report, outcome) + 1)
            except Exception as error:  # FR-083: record it and go on with the next file
                outcome, reason = "failed", str(error) or type(error).__name__
                report.failed += 1
                report.failures.append((source.name, reason))
            async with engine.begin() as conn:
                await conn.execute(
                    IngestionItem.__table__.insert().values(
                        run_id=run_id, source_path=source.name, outcome=outcome, reason=reason
                    )
                )

        async with engine.begin() as conn:
            report.superseded = await index.supersede_older_versions(conn)
            await conn.execute(
                update(IngestionRun)
                .where(IngestionRun.id == run_id)
                .values(added=report.added, changed=report.changed, unchanged=report.unchanged,
                        failed=report.failed, quarantined=report.quarantined, finished_at=func.now())
            )
    finally:
        await engine.dispose()
    report.seconds = time.monotonic() - started
    return report
