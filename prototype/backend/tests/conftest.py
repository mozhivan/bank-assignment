"""Shared fixtures (plan §11). Tests run against the `*_test` twins of the four databases,
through the HTTP API, with the mock model.

- `migrated_databases` (session): applies pending migrations to the test databases once.
- `clean_databases`: empties every table in the four test databases before a test.
- `app`, `client`: a fresh app and an httpx client over ASGI, with no network involved.
- `seeded`: the data set for `SEED_DAY` loaded into the test databases (users, `crm`,
  `core_banking`); built once per session, loaded per test.
- `spans`: an in-memory exporter on the app's tracer provider, emptied per test: what the
  telemetry dashboard would receive over OTLP (FR-062, NFR-006).
- `sign_in`: `await sign_in("rm_a")` returns a client signed in as that identity
  (keys in `seed/identities.py`); `client_as_rm_a`, `client_as_rm_b` and
  `client_as_team_lead` are the same, ready-made. They seed first and use the sign-in API
  of plan §5.1.
"""

from __future__ import annotations

import os
from datetime import date

# Before anything imports the settings: point at the test databases, export no telemetry.
os.environ["DATABASE_SUFFIX"] = "_test"
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = ""
# The mock answers at once; its delays are tested on their own (tests/unit/test_mock_client.py).
os.environ["MOCK_FIRST_TOKEN_MS"] = "0"
os.environ["MOCK_TOKEN_DELAY_MS"] = "0"

from collections.abc import AsyncIterator, Awaitable, Callable  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from opentelemetry import trace  # noqa: E402
from opentelemetry.sdk.trace import TracerProvider  # noqa: E402
from opentelemetry.sdk.trace.export import SimpleSpanProcessor  # noqa: E402
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402

from app.config import DATABASES, Settings, get_settings  # noqa: E402
from app.main import create_app  # noqa: E402
from seed.generators import Dataset, build_dataset  # noqa: E402
from seed.identities import IDENTITIES  # noqa: E402
from seed.loader import load_dataset  # noqa: E402

SEED_DAY = date(2026, 12, 9)

SignIn = Callable[[str], Awaitable[httpx.AsyncClient]]


@pytest.fixture(scope="session")
def settings() -> Settings:
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.database_suffix == "_test", "tests must never touch the demo databases"
    return settings


@pytest.fixture(scope="session")
def migrated_databases(settings: Settings) -> None:
    from jobs.migrate import migrate

    migrate()


@pytest.fixture
async def clean_databases(migrated_databases: None, settings: Settings) -> None:
    """TRUNCATE every table except Alembic's, as the owner (the only role allowed to empty
    the insert-only audit log; plan §5.9)."""
    for database in DATABASES:
        engine = create_async_engine(settings.database_url(database, admin=True))
        try:
            async with engine.begin() as conn:
                tables = (
                    await conn.execute(
                        text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename <> 'alembic_version'")
                    )
                ).scalars().all()
                if tables:
                    await conn.execute(text(f"TRUNCATE {', '.join(tables)} CASCADE"))
        finally:
            await engine.dispose()


@pytest.fixture
async def app(clean_databases: None, settings: Settings) -> AsyncIterator[FastAPI]:
    application = create_app(settings)
    yield application
    await application.state.databases.dispose()


def _client(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver")


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with _client(app) as c:
        yield c


_SPANS = InMemorySpanExporter()


@pytest.fixture
def spans(app: FastAPI) -> InMemorySpanExporter:
    """The app has installed the process-wide tracer provider by now; the exporter is attached to
    it once per process."""
    provider = trace.get_tracer_provider()
    assert isinstance(provider, TracerProvider)
    if not getattr(provider, "_test_spans_attached", False):
        provider.add_span_processor(SimpleSpanProcessor(_SPANS))
        provider._test_spans_attached = True
    _SPANS.clear()
    return _SPANS


@pytest.fixture(scope="session")
def dataset(settings: Settings) -> Dataset:
    return build_dataset(SEED_DAY, settings.demo_password)


@pytest.fixture
async def seeded(clean_databases: None, dataset: Dataset, settings: Settings) -> Dataset:
    await load_dataset(dataset, settings)
    return dataset


@pytest.fixture
async def sign_in(app: FastAPI, seeded: Dataset, settings: Settings) -> AsyncIterator[SignIn]:
    opened: list[httpx.AsyncClient] = []

    async def _sign_in(identity: str) -> httpx.AsyncClient:
        user = IDENTITIES[identity]
        c = _client(app)
        opened.append(c)
        response = await c.post("/api/auth/login", json={"username": user.username, "password": settings.demo_password})
        assert response.status_code == 200, f"sign-in as {user.username} failed: {response.text}"
        return c

    yield _sign_in
    for c in opened:
        await c.aclose()


@pytest.fixture
async def client_as_rm_a(sign_in: SignIn) -> httpx.AsyncClient:
    return await sign_in("rm_a")


@pytest.fixture
async def client_as_rm_b(sign_in: SignIn) -> httpx.AsyncClient:
    return await sign_in("rm_b")


@pytest.fixture
async def client_as_team_lead(sign_in: SignIn) -> httpx.AsyncClient:
    return await sign_in("team_lead")
