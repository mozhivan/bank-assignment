"""One async engine per database (NFR-005). Adapters get their own store's sessions only."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.config import DATABASES, Settings


class Databases:
    """The engines and session factories for the four stores, created once per process."""

    def __init__(self, settings: Settings) -> None:
        self.engines: dict[str, AsyncEngine] = {
            name: create_async_engine(settings.database_url(name), pool_pre_ping=True) for name in DATABASES
        }
        self.session_factories: dict[str, async_sessionmaker[AsyncSession]] = {
            name: async_sessionmaker(engine, expire_on_commit=False) for name, engine in self.engines.items()
        }

    async def ping(self, name: str) -> None:
        async with self.engines[name].connect() as conn:
            await conn.execute(text("SELECT 1"))

    async def dispose(self) -> None:
        for engine in self.engines.values():
            await engine.dispose()


@asynccontextmanager
async def job_engine(settings: Settings, database: str, **options: Any) -> AsyncIterator[AsyncEngine]:
    """A short-lived engine as the job role (migrations, seeding, ingestion, reset), disposed on
    exit so no connection outlives the job step."""
    engine = create_async_engine(settings.database_url(database, admin=True), **options)
    try:
        yield engine
    finally:
        await engine.dispose()
