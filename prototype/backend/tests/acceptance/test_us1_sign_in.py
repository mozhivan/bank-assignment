"""US-1 sign-in and sessions (T-030): AS-1.1 to AS-1.1d, AS-1.5, FR-001, FR-006, FR-007."""

from __future__ import annotations

import httpx
import pytest

from app.main import create_app
from seed.identities import IDENTITIES, RM_A, RM_B, TEAM_LEAD
from tests.db import audit_events, execute, fetch

SESSION_COOKIE = "rm_session"


async def login(client: httpx.AsyncClient, username: str, password: str) -> httpx.Response:
    return await client.post("/api/auth/login", json={"username": username, "password": password})


async def test_AS_1_1a_FR_001_password_sign_in_with_the_demo_password(client, seeded, settings):
    response = await login(client, RM_A.username, settings.demo_password)

    assert response.status_code == 200
    assert response.json()["user"]["username"] == RM_A.username
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{SESSION_COOKIE}=")
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie.replace("Strict", "strict")

    me = await client.get("/api/me")
    assert me.status_code == 200
    assert me.json()["user"]["display_name"] == RM_A.display_name
    assert me.json()["user"]["role"] == "rm"

    [event] = await audit_events(settings, "sign_in")
    assert (event["outcome"], event["detail"]["method"], event["target"]) == ("success", "password", RM_A.username)
    assert event["user_id"] is not None
    assert len(event["trace_id"]) == 32


async def test_AS_1_1_every_page_but_sign_in_needs_a_session_and_the_panel_lists_the_seeded_identities(
    client, seeded
):
    me = await client.get("/api/me")
    assert me.status_code == 401
    assert me.json()["error"]["code"] == "unauthenticated"

    config = (await client.get("/api/auth/config")).json()
    assert config["demo_quick_signin"] is True
    roles = sorted(i["role"] for i in config["demo_identities"])
    assert roles == ["rm", "rm", "team_lead"]  # 2 RMs and 1 Team Lead (spec §3)
    assert {i["username"] for i in config["demo_identities"]} == {u.username for u in IDENTITIES.values()}


@pytest.mark.parametrize("username", [RM_A.username, "no.such.user"])
async def test_AS_1_1b_wrong_password_gets_one_generic_message_and_is_audited(client, seeded, settings, username):
    response = await login(client, username, "not-the-password")

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "The username or password is incorrect."
    assert "set-cookie" not in response.headers
    assert (await client.get("/api/me")).status_code == 401

    [event] = await audit_events(settings, "sign_in")
    assert (event["outcome"], event["detail"]["method"], event["target"]) == ("failure", "password", username)


async def test_AS_1_1c_FR_006_quick_sign_in_without_a_password_is_audited_as_demo_quick(client, seeded, settings):
    response = await client.post("/api/auth/demo-login", json={"username": TEAM_LEAD.username})

    assert response.status_code == 200
    body = (await client.get("/api/me")).json()
    assert body["user"]["role"] == "team_lead"
    # A Team Lead sees the RMs of the team (AS-1.4 builds on this).
    assert {m["username"] for m in body["team_members"]} == {RM_A.username, RM_B.username}

    [event] = await audit_events(settings, "sign_in")
    assert (event["outcome"], event["detail"]["method"]) == ("success", "demo_quick")


async def test_AS_1_1d_FR_006_with_quick_sign_in_off_the_panel_is_hidden_and_its_endpoint_refuses(
    seeded, settings
):
    app = create_app(settings.model_copy(update={"demo_quick_signin": False}))
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
            config = (await client.get("/api/auth/config")).json()
            assert config == {"demo_quick_signin": False, "demo_identities": []}

            refused = await client.post("/api/auth/demo-login", json={"username": RM_A.username})
            assert refused.status_code == 404
            assert "set-cookie" not in refused.headers
            assert (await client.get("/api/me")).status_code == 401

            # Password sign-in is unaffected.
            assert (await login(client, RM_A.username, settings.demo_password)).status_code == 200
    finally:
        await app.state.databases.dispose()

    methods = [(e["outcome"], e["detail"]["method"]) for e in await audit_events(settings, "sign_in")]
    assert methods == [("failure", "demo_quick"), ("success", "password")]


async def test_AS_1_5_FR_007_sign_out_ends_the_session_immediately(client, seeded, settings):
    await login(client, RM_A.username, settings.demo_password)
    assert (await client.get("/api/me")).status_code == 200

    response = await client.post("/api/auth/logout")

    assert response.status_code == 204
    assert f'{SESSION_COOKIE}=""' in response.headers["set-cookie"]
    assert (await client.get("/api/me")).status_code == 401
    assert await fetch(settings, "assistant", "SELECT id FROM sessions") == []
    [event] = await audit_events(settings, "sign_out")
    assert (event["outcome"], event["target"]) == ("success", RM_A.username)


async def test_FR_007_a_session_expires_after_the_idle_period_and_activity_keeps_it_alive(client, seeded, settings):
    await login(client, RM_A.username, settings.demo_password)
    idle = settings.session_idle_minutes

    await execute(settings, "assistant", f"UPDATE sessions SET last_seen_at = now() - interval '{idle - 1} minutes'")
    assert (await client.get("/api/me")).status_code == 200  # still inside the idle period, and the clock restarts
    [session] = await fetch(settings, "assistant", "SELECT now() - last_seen_at < interval '1 minute' AS fresh FROM sessions")
    assert session["fresh"]

    await execute(settings, "assistant", f"UPDATE sessions SET last_seen_at = now() - interval '{idle + 1} minutes'")
    expired = await client.get("/api/me")
    assert expired.status_code == 401
    assert expired.json()["error"]["code"] == "session_expired"
    assert await fetch(settings, "assistant", "SELECT id FROM sessions") == []


async def test_FR_001_passwords_are_stored_only_as_salted_argon2_hashes(seeded, settings):
    rows = await fetch(settings, "assistant", "SELECT password_hash FROM users")
    hashes = [r["password_hash"] for r in rows]
    assert len(hashes) == 3
    assert all(h.startswith("$argon2id$") and settings.demo_password not in h for h in hashes)
    assert len(set(hashes)) == 3  # each has its own salt
