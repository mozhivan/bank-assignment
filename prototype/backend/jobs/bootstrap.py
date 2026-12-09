"""Runs before the backend on every `make up` (AS-8.1, AS-8.1a, plan §9.1): generate the
Reference Documents if missing, migrate, seed once, ingest only into an empty knowledge base,
and warn when the seed day is getting old (FR-104). It never re-seeds by itself."""

from __future__ import annotations

import asyncio
import sys
from datetime import date

from app.config import Settings, get_settings
from docgen.generate import generate
from ingestion.runs import SOURCE_DIR, ingest
from jobs.migrate import migrate
from jobs.seed import seed_once


def stale_warning(seed_day: date, today: date, stale_days: int) -> str | None:
    age = (today - seed_day).days
    if age <= stale_days:
        return None
    return f'⚠ Seed data is {age} days old. Run "make refresh" or "pnpm run refresh" before a demo.'


async def bootstrap(settings: Settings, today: date | None = None, emit=print) -> None:
    today = today or date.today()
    if any(SOURCE_DIR.glob("RD-*")):
        emit(f"[docs] skipped: {len(list(SOURCE_DIR.glob('RD-*')))} Reference Documents present")
    else:
        emit(f"[docs] generated {len(await asyncio.to_thread(generate, SOURCE_DIR))} Reference Documents")
    for database, revisions in (await asyncio.to_thread(migrate)).items():
        outcome = f"applied {', '.join(revisions)}" if revisions else "up to date"
        emit(f"[migrate] {database}{settings.database_suffix}: {outcome}")
    result = await seed_once(settings, today)
    emit(f"[seed] {result.summary()}")
    emit(f"[ingest] {(await ingest(settings, if_empty=True)).summary()}")
    if warning := stale_warning(result.marker.seed_day, today, settings.seed_stale_days):
        emit(warning)


def main() -> int:
    asyncio.run(bootstrap(get_settings(), emit=lambda line: print(line, flush=True)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
