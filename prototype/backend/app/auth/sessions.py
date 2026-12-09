"""Server-side sessions (plan §5.1, FR-007): a random 256-bit ID in an `HttpOnly`,
`SameSite=Strict` cookie, a row in `assistant.sessions`, and expiry after
`SESSION_IDLE_MINUTES` without a request."""

from __future__ import annotations

import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import Request, Response
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.assistant import Session, User

SESSION_COOKIE = "rm_session"


@dataclass(frozen=True)
class SignedInUser:
    """Who a request comes from. The Principal (app/auth/principal.py) adds the Portfolio."""

    id: uuid.UUID
    username: str
    display_name: str
    role: str  # "rm" | "team_lead"
    team_id: uuid.UUID
    session_id: str

    @classmethod
    def of(cls, user: User, session_id: str) -> SignedInUser:
        return cls(user.id, user.username, user.display_name, user.role, user.team_id, session_id)


async def start_session(db: AsyncSession, user_id: uuid.UUID) -> str:
    session_id = secrets.token_hex(32)  # 256 bits
    db.add(Session(id=session_id, user_id=user_id))
    await db.commit()
    return session_id


async def resume_session(db: AsyncSession, session_id: str, idle_minutes: int) -> SignedInUser | None:
    """The session's user, with its idle clock reset; None, and the row removed, once it has been
    idle for longer than `idle_minutes`."""
    row = (
        await db.execute(select(Session, User).join(User, User.id == Session.user_id).where(Session.id == session_id))
    ).first()
    if row is None:
        return None
    session, user = row
    now = datetime.now(UTC)
    if now - session.last_seen_at > timedelta(minutes=idle_minutes):
        await db.delete(session)
        await db.commit()
        return None
    session.last_seen_at = now
    await db.commit()
    return SignedInUser.of(user, session_id)


async def end_session(db: AsyncSession, session_id: str) -> None:
    await db.execute(delete(Session).where(Session.id == session_id))
    await db.commit()


def set_session_cookie(response: Response, session_id: str) -> None:
    # Not `Secure`: the prototype is served over plain HTTP on localhost (production uses TLS).
    response.set_cookie(SESSION_COOKIE, session_id, httponly=True, samesite="strict", path="/")


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, httponly=True, samesite="strict", path="/")


def session_id_of(request: Request) -> str | None:
    return request.cookies.get(SESSION_COOKIE)
