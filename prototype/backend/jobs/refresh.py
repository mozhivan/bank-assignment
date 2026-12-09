"""`make refresh` (FR-105, AS-8.2b): re-seed the business data (`crm`, `core_banking`) with
today's dates and clear the Digest cache. IDs come from business keys, so they don't change,
and the knowledge base, users and the assistant's history (Drafts, traces, audit log, eval
results) are left alone. No ingestion runs."""

from __future__ import annotations

import asyncio
import sys
from datetime import date

from app.clock import business_today
from app.config import Settings, get_settings
from jobs.seed import read_marker, seed_once, write_marker
from seed.generators import build_dataset
from seed.loader import clear_business_data, load_dataset


async def refresh(settings: Settings, today: date | None = None) -> str:
    today = today or business_today(settings)
    if await read_marker(settings) is None:  # never seeded: a plain seed does the job
        return (await seed_once(settings, today)).summary()
    await clear_business_data(settings, include_users=False)
    dataset = build_dataset(today, settings.demo_password)
    await load_dataset(dataset, settings, databases=("crm", "core_banking"))
    await write_marker(settings, today)
    return (f"re-seeded {len(dataset.crm['customers'])} Customers with seed day {today}; Digest cache cleared; "
            "knowledge base and history kept")


def main() -> int:
    print(f"[refresh] {asyncio.run(refresh(get_settings()))}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
