"""Apply pending migrations to the four databases (T-005). Safe to run any number of times:
an up-to-date database is left alone.

    python -m jobs.migrate                          # crm, core_banking, knowledge, assistant
    DATABASE_SUFFIX=_test python -m jobs.migrate    # their *_test twins
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import DATABASES, get_settings

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"


def alembic_config(database: str) -> Config:
    return Config(str(ALEMBIC_INI), ini_section=database)


async def _applied_heads(database: str) -> set[str]:
    engine = create_async_engine(get_settings().database_url(database, admin=True))
    try:
        async with engine.connect() as conn:
            return set(await conn.run_sync(lambda c: MigrationContext.configure(c).get_current_heads()))
    finally:
        await engine.dispose()


def pending(database: str) -> list[str]:
    """Revisions not yet applied to `database`, oldest first."""
    applied = asyncio.run(_applied_heads(database))
    todo: list[str] = []
    for revision in ScriptDirectory.from_config(alembic_config(database)).walk_revisions():  # newest first
        if revision.revision in applied:
            break
        todo.append(revision.revision)
    return list(reversed(todo))


def migrate() -> dict[str, list[str]]:
    """Upgrade every database that has pending revisions; return what was applied to each."""
    applied: dict[str, list[str]] = {}
    for database in DATABASES:
        todo = pending(database)
        if todo:
            command.upgrade(alembic_config(database), "head")
        applied[database] = todo
    return applied


def describe(applied: dict[str, list[str]], suffix: str) -> list[str]:
    """One `[migrate]` line per database, as every job prints them."""
    return [
        f"[migrate] {database}{suffix}: " + (f"applied {', '.join(revisions)}" if revisions else "up to date")
        for database, revisions in applied.items()
    ]


def main() -> int:
    for line in describe(migrate(), get_settings().database_suffix):
        print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
