"""Sign-in, quick sign-in, sign-out and the signed-in identity (plan §5.1, §7; FR-001, FR-006,
FR-007, FR-061). Every sign-in attempt and every sign-out is audited with its method."""

from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit.writer import record_audit
from app.auth.dependencies import AppDatabases, AppSettings, AssistantDb, CurrentUser
from app.auth.passwords import password_matches
from app.auth.sessions import (
    SignedInUser,
    clear_session_cookie,
    end_session,
    resume_session,
    session_id_of,
    set_session_cookie,
    start_session,
)
from app.db.engines import Databases
from app.db.models.assistant import User
from app.errors import ApiError

router = APIRouter(tags=["auth"])

Method = Literal["password", "demo_quick"]
# One message for a wrong password and an unknown username, so neither is revealed (AS-1.1b).
WRONG_CREDENTIALS = "The username or password is incorrect."


class Person(BaseModel):
    id: uuid.UUID
    username: str
    display_name: str
    role: Literal["rm", "team_lead"]


class SignedInPerson(Person):
    team_id: uuid.UUID


class Me(BaseModel):
    user: SignedInPerson
    # The RMs a Team Lead oversees; empty for an RM (AS-1.4).
    team_members: list[Person]


class AuthConfig(BaseModel):
    demo_quick_signin: bool
    # The seeded identities for the "Demo only" panel; empty when quick sign-in is off.
    demo_identities: list[Person]


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=200)


class QuickSignIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)


async def _user_by_name(db: AsyncSession, username: str) -> User | None:
    return (await db.execute(select(User).where(User.username == username))).scalar_one_or_none()


async def _me(db: AsyncSession, user: SignedInUser) -> Me:
    members: list[User] = []
    if user.role == "team_lead":
        members = list(
            (
                await db.execute(
                    select(User).where(User.team_id == user.team_id, User.role == "rm").order_by(User.display_name)
                )
            ).scalars()
        )
    return Me(
        user=SignedInPerson(
            id=user.id, username=user.username, display_name=user.display_name, role=user.role, team_id=user.team_id
        ),
        team_members=[Person.model_validate(m, from_attributes=True) for m in members],
    )


async def _sign_in(
    request: Request,
    response: Response,
    db: AsyncSession,
    databases: Databases,
    *,
    attempted: str,
    user: User | None,
    method: Method,
    ok: bool,
) -> Me:
    """Start a session for `user` if `ok`; otherwise audit the failure and answer 401."""
    if user is None or not ok:
        await record_audit(
            databases,
            action="sign_in",
            outcome="failure",
            user_id=user.id if user else None,
            target=attempted,
            detail={"method": method, "reason": "wrong_password" if user else "unknown_user"},
        )
        raise ApiError(401, "invalid_credentials", WRONG_CREDENTIALS)
    if previous := session_id_of(request):  # a new sign-in replaces any session the browser had
        await end_session(db, previous)
    session_id = await start_session(db, user.id)
    set_session_cookie(response, session_id)
    await record_audit(
        databases, action="sign_in", outcome="success", user_id=user.id, target=user.username, detail={"method": method}
    )
    return await _me(db, SignedInUser.of(user, session_id))


@router.get("/auth/config", response_model=AuthConfig)
async def auth_config(db: AssistantDb, settings: AppSettings) -> AuthConfig:
    identities: list[User] = []
    if settings.demo_quick_signin:
        identities = list((await db.execute(select(User).order_by(User.role, User.username))).scalars())
    return AuthConfig(
        demo_quick_signin=settings.demo_quick_signin,
        demo_identities=[Person.model_validate(u, from_attributes=True) for u in identities],
    )


@router.post("/auth/login", response_model=Me)
async def login(body: Credentials, request: Request, response: Response, db: AssistantDb, databases: AppDatabases) -> Me:
    user = await _user_by_name(db, body.username)
    ok = password_matches(user.password_hash if user else None, body.password)
    return await _sign_in(
        request, response, db, databases, attempted=body.username, user=user, method="password", ok=ok
    )


@router.post("/auth/demo-login", response_model=Me)
async def demo_login(
    body: QuickSignIn, request: Request, response: Response, db: AssistantDb, databases: AppDatabases, settings: AppSettings
) -> Me:
    if not settings.demo_quick_signin:
        # Switched off: the endpoint answers as if it didn't exist (FR-006, AS-1.1d).
        await record_audit(
            databases,
            action="sign_in",
            outcome="failure",
            target=body.username,
            detail={"method": "demo_quick", "reason": "quick_signin_off"},
        )
        raise ApiError(404, "not_found", "Not found.")
    user = await _user_by_name(db, body.username)
    return await _sign_in(
        request, response, db, databases, attempted=body.username, user=user, method="demo_quick", ok=True
    )


@router.post("/auth/logout", status_code=204)
async def logout(request: Request, db: AssistantDb, databases: AppDatabases, settings: AppSettings) -> Response:
    """Ends the session and clears the cookie. Only a live session is audited as a sign-out."""
    response = Response(status_code=204)
    clear_session_cookie(response)
    session_id = session_id_of(request)
    if session_id and (user := await resume_session(db, session_id, settings.session_idle_minutes)):
        await end_session(db, session_id)
        await record_audit(databases, action="sign_out", outcome="success", user_id=user.id, target=user.username)
    return response


@router.get("/me", response_model=Me)
async def me(user: CurrentUser, db: AssistantDb) -> Me:
    return await _me(db, user)
