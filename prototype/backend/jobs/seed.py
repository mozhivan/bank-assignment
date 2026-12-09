"""Seed once (FR-102): load the synthetic data set unless `assistant.seed_state` says it is
already there. Only refresh and reset seed again."""

from __future__ import annotations

import asyncio
import sys
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings, get_settings
from app.db.models.assistant import SeedState
from seed.generators import DATASET_VERSION, build_dataset
from seed.loader import clear_business_data, load_dataset


@dataclass(frozen=True)
class Marker:
    seed_day: date
    dataset_version: str


@dataclass(frozen=True)
class SeedResult:
    seeded: bool
    marker: Marker
    customers: int = 0

    def summary(self) -> str:
        if not self.seeded:
            return (f"skipped: already seeded for {self.marker.seed_day} "
                    f"(data set {self.marker.dataset_version})")
        return f"seeded {self.customers} Customers for seed day {self.marker.seed_day} (data set {DATASET_VERSION})"


async def read_marker(settings: Settings) -> Marker | None:
    engine = create_async_engine(settings.database_url("assistant", admin=True))
    try:
        async with engine.connect() as conn:
            row = (await conn.execute(select(SeedState.seed_day, SeedState.dataset_version))).first()
    finally:
        await engine.dispose()
    return Marker(row.seed_day, row.dataset_version) if row else None


async def write_marker(settings: Settings, seed_day: date) -> Marker:
    statement = insert(SeedState).values(id=1, seed_day=seed_day, dataset_version=DATASET_VERSION)
    statement = statement.on_conflict_do_update(
        index_elements=[SeedState.id],
        set_={"seed_day": seed_day, "dataset_version": DATASET_VERSION, "seeded_at": statement.excluded.seeded_at},
    )
    engine = create_async_engine(settings.database_url("assistant", admin=True))
    try:
        async with engine.begin() as conn:
            await conn.execute(statement)
    finally:
        await engine.dispose()
    return Marker(seed_day, DATASET_VERSION)


async def seed_once(settings: Settings, today: date | None = None) -> SeedResult:
    marker = await read_marker(settings)
    if marker:
        return SeedResult(False, marker)
    today = today or date.today()
    # No marker means no finished seed: clear what an interrupted one may have left.
    await clear_business_data(settings, include_users=True)
    dataset = build_dataset(today, settings.demo_password)
    await load_dataset(dataset, settings)
    return SeedResult(True, await write_marker(settings, today), len(dataset.crm["customers"]))


def main() -> int:
    print(f"[seed] {asyncio.run(seed_once(get_settings())).summary()}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
