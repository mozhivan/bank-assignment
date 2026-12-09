"""Writes a built data set into the databases, as the job role (plan §5.12). The seed, refresh
and reset jobs (T-011) decide when; this module only knows how."""

from __future__ import annotations

from sqlalchemy import MetaData, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import Settings
from app.db.models import assistant, core_banking, crm
from seed.generators import Dataset

METADATA: dict[str, MetaData] = {
    "crm": crm.Base.metadata,
    "core_banking": core_banking.Base.metadata,
    "assistant": assistant.Base.metadata,
}


async def load_dataset(
    dataset: Dataset, settings: Settings, databases: tuple[str, ...] = ("crm", "core_banking", "assistant")
) -> dict[str, int]:
    """Insert every row of the named databases, one transaction each, parents before children.
    Refresh passes only `crm` and `core_banking`. Returns the row count per `database.table`."""
    counts: dict[str, int] = {}
    for database in databases:
        tables = getattr(dataset, database)
        engine = create_async_engine(settings.database_url(database, admin=True))
        try:
            async with engine.begin() as conn:
                for table, rows in tables.items():  # dicts keep the parent-first order
                    if rows:
                        await conn.execute(METADATA[database].tables[table].insert(), rows)
                    counts[f"{database}.{table}"] = len(rows)
        finally:
            await engine.dispose()
    return counts


async def clear_business_data(settings: Settings, *, include_users: bool = False) -> None:
    """Empty `crm` and `core_banking` and the Digest cache. With `include_users`, the seeded
    users and everything that hangs off them in `assistant` go too (tests only)."""
    plan = {
        "crm": list(METADATA["crm"].tables),
        "core_banking": list(METADATA["core_banking"].tables),
        "assistant": ["digest_cache", *(["users"] if include_users else [])],
    }
    for database, tables in plan.items():
        engine = create_async_engine(settings.database_url(database, admin=True))
        try:
            async with engine.begin() as conn:
                await conn.execute(text(f"TRUNCATE {', '.join(tables)} CASCADE"))
        finally:
            await engine.dispose()
