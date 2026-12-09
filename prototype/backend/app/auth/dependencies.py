"""FastAPI dependencies for the signed-in user. Every route except `auth/*` and `health` needs a
session (plan §7)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.sessions import SignedInUser, resume_session, session_id_of
from app.config import Settings
from app.db.engines import Databases
from app.errors import ApiError


def get_databases(request: Request) -> Databases:
    return request.app.state.databases


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


async def assistant_db(databases: Annotated[Databases, Depends(get_databases)]) -> AsyncIterator[AsyncSession]:
    async with databases.session_factories["assistant"]() as db:
        yield db


async def current_user(
    request: Request,
    db: Annotated[AsyncSession, Depends(assistant_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> SignedInUser:
    session_id = session_id_of(request)
    if not session_id:
        raise ApiError(401, "unauthenticated", "Sign in to continue.")
    user = await resume_session(db, session_id, settings.session_idle_minutes)
    if user is None:
        raise ApiError(401, "session_expired", "Your session has ended. Sign in again.")
    return user


CurrentUser = Annotated[SignedInUser, Depends(current_user)]
AssistantDb = Annotated[AsyncSession, Depends(assistant_db)]
AppDatabases = Annotated[Databases, Depends(get_databases)]
AppSettings = Annotated[Settings, Depends(get_app_settings)]
