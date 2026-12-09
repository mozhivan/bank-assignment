"""Placeholder acceptance tests: the harness reaches the test databases through the API.
Named without requirement IDs, so they cover nothing in the matrix (T-007)."""

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


async def test_health_reports_the_four_test_databases(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "databases": {"crm": "ok", "core_banking": "ok", "knowledge": "ok", "assistant": "ok"},
    }


async def test_unknown_route_uses_the_standard_error_shape(client):
    response = await client.get("/api/does-not-exist")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "not_found"
    assert len(error["trace_id"]) == 32  # the request's OpenTelemetry trace ID (NFR-006)


async def test_tables_start_empty_and_point_at_test_databases(client, settings):
    engine = create_async_engine(settings.database_url("assistant"))
    try:
        async with engine.connect() as conn:
            name = (await conn.execute(text("SELECT current_database()"))).scalar_one()
            audit_rows = (await conn.execute(text("SELECT count(*) FROM audit_events"))).scalar_one()
    finally:
        await engine.dispose()
    assert name == "assistant_test"
    assert audit_rows == 0


async def test_unexpected_error_hides_the_detail_and_keeps_the_trace_id(app):
    async def boom() -> None:
        raise RuntimeError("secret detail")

    app.add_api_route("/api/test-boom", boom)
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/test-boom")
    assert response.status_code == 500
    error = response.json()["error"]
    assert error["code"] == "internal_error"
    assert "secret detail" not in response.text
    assert error["trace_id"] and len(error["trace_id"]) == 32
