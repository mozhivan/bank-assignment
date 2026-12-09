"""Loading the data set into the databases (FR-100, NFR-002): twice in a row gives identical rows."""

from __future__ import annotations

from datetime import date

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from seed.generators import build_dataset
from seed.loader import clear_business_data, load_dataset

SEED_DAY = date(2026, 12, 9)
# Columns that differ between loads by design: insert time, and argon2's random salt.
VOLATILE = {"created_at", "password_hash"}


async def snapshot(settings) -> dict[str, list[tuple]]:
    rows: dict[str, list[tuple]] = {}
    for database in ("crm", "core_banking", "assistant"):
        engine = create_async_engine(settings.database_url(database, admin=True))
        try:
            async with engine.connect() as conn:
                tables = (
                    await conn.execute(
                        text("SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename <> 'alembic_version'")
                    )
                ).scalars().all()
                for table in sorted(tables):
                    result = await conn.execute(text(f"SELECT * FROM {table} ORDER BY 1"))
                    keep = [i for i, c in enumerate(result.keys()) if c not in VOLATILE]
                    rows[f"{database}.{table}"] = [tuple(r[i] for i in keep) for r in result]
        finally:
            await engine.dispose()
    return rows


async def test_FR_100_seeding_twice_with_the_same_seed_day_gives_identical_rows(clean_databases, settings):
    await load_dataset(build_dataset(SEED_DAY), settings)
    first = await snapshot(settings)
    assert len(first["crm.customers"]) >= 20
    assert len(first["core_banking.transactions"]) > 1000

    await clear_business_data(settings, include_users=True)
    await load_dataset(build_dataset(SEED_DAY), settings)
    assert await snapshot(settings) == first
