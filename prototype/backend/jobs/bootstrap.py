"""Runs before the backend on every `make up` (AS-8.1, AS-8.1a, plan §9.1): generate the
Reference Documents if missing, migrate, seed once, ingest only into an empty knowledge base,
and warn when the seed day is getting old (FR-104). It never re-seeds by itself."""

from __future__ import annotations

import asyncio
import sys
from datetime import date
from pathlib import Path

from app.clock import business_today
from app.config import Settings, get_settings
from docgen.generate import generate
from ingestion.runs import SOURCE_DIR, ingest
from jobs.migrate import describe, migrate
from jobs.seed import seed_once


def stale_warning(seed_day: date, today: date, stale_days: int) -> str | None:
    age = (today - seed_day).days
    if age <= stale_days:
        return None
    return f'⚠ Seed data is {age} days old. Run "make refresh" or "pnpm run refresh" before a demo.'


async def bootstrap(
    settings: Settings, today: date | None = None, emit=print, source_dir: Path = SOURCE_DIR
) -> None:
    today = today or business_today(settings)
    if present := list(source_dir.glob("RD-*")):
        emit(f"[docs] skipped: {len(present)} Reference Documents present")
    else:
        emit(f"[docs] generated {len(await asyncio.to_thread(generate, source_dir))} Reference Documents")
    for line in describe(await asyncio.to_thread(migrate), settings.database_suffix):
        emit(line)
    result = await seed_once(settings, today)
    emit(f"[seed] {result.summary()}")
    emit(f"[ingest] {(await ingest(settings, source_dir, if_empty=True)).summary()}")
    if warning := stale_warning(result.marker.seed_day, today, settings.seed_stale_days):
        emit(warning)


def main() -> int:
    asyncio.run(bootstrap(get_settings(), emit=lambda line: print(line, flush=True)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
