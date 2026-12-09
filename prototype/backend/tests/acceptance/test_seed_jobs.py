"""T-011: seed once, refresh, reset and bootstrap, against the `*_test` databases
(FR-102, FR-104, FR-105, AS-8.1, AS-8.1a, AS-8.2, AS-8.2a, AS-8.2b)."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from jobs.bootstrap import bootstrap, stale_warning
from jobs.refresh import refresh
from jobs.reset import reset
from jobs.seed import seed_once

TODAY = date(2026, 12, 9)
COUNTED = {
    "crm": ("customers", "contacts", "call_reports", "follow_up_tasks", "news_items"),
    "core_banking": ("accounts", "transactions", "facilities", "kyc_reviews"),
    "assistant": ("users", "seed_state"),
    "knowledge": ("documents", "passages", "ingestion_runs"),
}


@pytest.fixture
async def db(clean_databases, settings):
    """Run SQL as the job role against one of the four test databases."""
    engines = {name: create_async_engine(settings.database_url(name, admin=True)) for name in COUNTED}

    async def _db(database: str, sql: str, **params):
        async with engines[database].begin() as conn:
            result = await conn.execute(text(sql), params)
            return result.mappings().all() if result.returns_rows else None

    async def _release():
        """Close pooled connections; the engines reconnect on next use."""
        for engine in engines.values():
            await engine.dispose()

    _db.release = _release
    yield _db
    await _release()


async def counts(db) -> dict[str, int]:
    return {
        f"{database}.{table}": (await db(database, f"SELECT count(*) AS n FROM {table}"))[0]["n"]
        for database, tables in COUNTED.items()
        for table in tables
    }


async def run_bootstrap(settings, today=TODAY) -> list[str]:
    lines: list[str] = []
    await bootstrap(settings, today, emit=lines.append)
    return lines


def line(lines: list[str], prefix: str) -> str:
    return next(entry for entry in lines if entry.startswith(prefix))


async def add_history(db, customer_id) -> uuid.UUID:
    """A Draft, a trace, an audit event and a Digest cache entry, as the app would write them."""
    [owner] = await db("assistant", "SELECT id FROM users WHERE username = 'rm.aisha'")
    draft_id = uuid.uuid4()
    await db("assistant", "INSERT INTO traces (trace_id, user_id, kind, started_at) VALUES ('t1', :u, 'qa', now())",
             u=owner["id"])
    await db("assistant", "INSERT INTO drafts (id, batch_id, kind, payload, owner_id, customer_id, trace_id) "
             "VALUES (:id, :b, 'task', '{}', :u, :c, 't1')", id=draft_id, b=uuid.uuid4(), u=owner["id"], c=customer_id)
    await db("assistant", "INSERT INTO audit_events (trace_id, user_id, action, outcome) "
             "VALUES ('t1', :u, 'qa.ask', 'ok')", u=owner["id"])
    await db("assistant", "INSERT INTO digest_cache (rm_id, as_of_date, payload) VALUES (:u, :d, '{}')",
             u=owner["id"], d=TODAY)
    return draft_id


async def test_FR_102_AS_8_1_AS_8_1a_bootstrap_seeds_and_ingests_once_then_skips_both(settings, db):
    first = await run_bootstrap(settings)
    assert line(first, "[seed]").startswith("[seed] seeded 24 Customers")
    assert line(first, "[ingest]").startswith("[ingest] 12 added")
    after_first = await counts(db)
    assert after_first["crm.customers"] == 24 and after_first["knowledge.documents"] == 12

    second = await run_bootstrap(settings, TODAY + timedelta(days=1))
    assert line(second, "[seed]").startswith("[seed] skipped")
    assert line(second, "[ingest]").startswith("[ingest] skipped")
    assert all(entry.endswith("up to date") for entry in second if entry.startswith("[migrate]"))
    assert await counts(db) == after_first  # no duplicates, no repeated work


async def test_FR_102_seed_job_reports_already_seeded(settings, db):
    assert (await seed_once(settings, TODAY)).seeded
    again = await seed_once(settings, TODAY + timedelta(days=3))
    assert not again.seeded and again.marker.seed_day == TODAY
    assert "skipped" in again.summary()


async def test_FR_104_AS_8_2a_a_seed_older_than_seven_days_prints_the_warning_and_is_kept(settings, db):
    await seed_once(settings, TODAY - timedelta(days=8))
    lines = await run_bootstrap(settings)
    assert 'Seed data is 8 days old. Run "make refresh" or "pnpm run refresh" before a demo.' in lines[-1]
    assert (await db("assistant", "SELECT seed_day FROM seed_state"))[0]["seed_day"] == TODAY - timedelta(days=8)


def test_FR_104_seven_days_is_not_yet_stale():
    assert stale_warning(TODAY - timedelta(days=7), TODAY, 7) is None
    assert stale_warning(TODAY - timedelta(days=8), TODAY, 7) is not None


async def test_FR_105_AS_8_2b_refresh_moves_dates_and_keeps_ids_knowledge_and_history(settings, db):
    await run_bootstrap(settings, TODAY - timedelta(days=10))
    customers_before = await db("crm", "SELECT id, code FROM customers ORDER BY code")
    users_before = await db("assistant", "SELECT id, password_hash FROM users ORDER BY username")
    draft_id = await add_history(db, customers_before[0]["id"])
    knowledge_before = {k: v for k, v in (await counts(db)).items() if k.startswith("knowledge.")}

    summary = await refresh(settings, TODAY)

    assert "Digest cache cleared" in summary
    assert await db("crm", "SELECT id, code FROM customers ORDER BY code") == customers_before
    [latest] = await db("core_banking", "SELECT max(booked_on) AS day FROM transactions")
    assert latest["day"] == TODAY
    assert (await db("assistant", "SELECT seed_day FROM seed_state"))[0]["seed_day"] == TODAY
    assert await db("assistant", "SELECT 1 FROM digest_cache") == []
    # History, users and knowledge are untouched, and the Draft still points at its Customer.
    [draft] = await db("assistant", "SELECT customer_id FROM drafts WHERE id = :id", id=draft_id)
    assert draft["customer_id"] == customers_before[0]["id"]
    assert len(await db("assistant", "SELECT 1 FROM traces")) == 1
    assert len(await db("assistant", "SELECT 1 FROM audit_events")) == 1
    assert await db("assistant", "SELECT id, password_hash FROM users ORDER BY username") == users_before
    assert {k: v for k, v in (await counts(db)).items() if k.startswith("knowledge.")} == knowledge_before


async def test_FR_105_AS_8_2_reset_wipes_everything_and_restores_the_starting_state(settings, db):
    await run_bootstrap(settings, TODAY - timedelta(days=10))
    starting = await counts(db)
    [customer] = await db("crm", "SELECT id FROM customers LIMIT 1")
    await add_history(db, customer["id"])
    [rm] = await db("crm", "SELECT rm_id FROM customers WHERE id = :c", c=customer["id"])
    await db("crm", "INSERT INTO outbox_emails (id, rm_id, customer_id, subject, body, batch_id, approved_at) "
             "VALUES (gen_random_uuid(), :r, :c, 's', 'b', gen_random_uuid(), now())", r=rm["rm_id"], c=customer["id"])
    await db.release()  # pooled connections would keep the databases in use

    lines: list[str] = []
    await reset(settings, TODAY, emit=lines.append)

    assert lines[0].startswith("[reset] dropped and recreated crm_test, core_banking_test")
    assert await counts(db) == {**starting, "knowledge.ingestion_runs": 1}
    for table in ("drafts", "traces", "audit_events", "digest_cache"):
        assert await db("assistant", f"SELECT 1 FROM {table}") == [], table
    assert await db("crm", "SELECT 1 FROM outbox_emails") == []
    assert (await db("assistant", "SELECT seed_day FROM seed_state"))[0]["seed_day"] == TODAY


async def test_AS_8_1_bootstrap_generates_the_documents_when_they_are_missing(settings, db, tmp_path):
    output = tmp_path / "output"
    lines: list[str] = []
    await bootstrap(settings, TODAY, emit=lines.append, source_dir=output)
    assert line(lines, "[docs]") == "[docs] generated 12 Reference Documents"
    assert line(lines, "[ingest]").startswith("[ingest] 12 added")
    assert len(list(output.glob("RD-*"))) == 12


async def test_FR_010_the_jobs_date_their_data_by_the_business_date_in_dubai(db, settings, monkeypatch):
    """At 01:00 in Dubai (21:00 UTC the day before), seeding and refreshing use Dubai's date,
    as the Digest does (ticket 42)."""
    monkeypatch.setattr("app.clock.utc_now", lambda: datetime(2026, 12, 9, 21, 0, tzinfo=UTC))
    lines = await run_bootstrap(settings, today=None)
    assert any("seed day 2026-12-10" in line for line in lines), lines
    assert "seed day 2026-12-10" in await refresh(settings)
