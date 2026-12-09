"""`make reset` (FR-105, AS-8.2): drop and recreate the four databases, then migrate, seed and
ingest. Everything goes, the assistant's history and the knowledge base included.

The init script revokes CONNECT on the `postgres` database, so the job role has no neutral
database to work from. It rebuilds in two hops instead: from the first store it recreates the
other three, then from a fresh one it recreates the first. New databases copy template1, which
already has pgvector. A database still in use can't be dropped: the wrapper stops the backend
first."""

from __future__ import annotations

import asyncio
import sys
from datetime import date

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import DATABASES, Settings, get_settings
from ingestion.runs import ingest
from jobs.migrate import migrate
from jobs.seed import seed_once


class ResetError(RuntimeError):
    pass


async def _recreate(settings: Settings, via: str, databases: list[str]) -> None:
    url = make_url(settings.database_url(via, admin=True))
    engine = create_async_engine(url, isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as conn:
            for database in databases:
                name = f"{database}{settings.database_suffix}"
                try:
                    await conn.execute(text(f'DROP DATABASE IF EXISTS "{name}"'))
                except DBAPIError as error:
                    raise ResetError(
                        f"cannot drop {name}: it is still in use. Stop the backend first "
                        "(`make reset` does this for you)."
                    ) from error
                await conn.execute(text(f'CREATE DATABASE "{name}"'))
                await conn.execute(text(f'REVOKE CONNECT ON DATABASE "{name}" FROM PUBLIC'))
                await conn.execute(text(f'GRANT CONNECT ON DATABASE "{name}" TO "{settings.postgres_app_user}"'))
    finally:
        await engine.dispose()


async def recreate_databases(settings: Settings) -> None:
    first, *others = DATABASES
    await _recreate(settings, via=first, databases=others)
    await _recreate(settings, via=others[0], databases=[first])


async def reset(settings: Settings, today: date | None = None, emit=print) -> None:
    await recreate_databases(settings)
    emit(f"[reset] dropped and recreated {', '.join(d + settings.database_suffix for d in DATABASES)}")
    for database, revisions in (await asyncio.to_thread(migrate)).items():
        emit(f"[migrate] {database}{settings.database_suffix}: applied {', '.join(revisions) or 'nothing'}")
    emit(f"[seed] {(await seed_once(settings, today)).summary()}")
    emit(f"[ingest] {(await ingest(settings)).summary()}")


def main() -> int:
    try:
        asyncio.run(reset(get_settings(), emit=lambda line: print(line, flush=True)))
    except ResetError as error:
        print(f"[reset] {error}", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
