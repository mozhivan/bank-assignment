"""Today's date for features that work "as of today" (the Digest, the default meeting date, the
seed's day). It is the business date in `BUSINESS_TIMEZONE` (Asia/Dubai), not the UTC date, so it
turns over at midnight in Dubai (ticket 42). Timestamps are still stored in UTC."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends

from app.config import Settings, get_settings


def utc_now() -> datetime:
    return datetime.now(UTC)


def business_today(settings: Settings, now: datetime | None = None) -> date:
    return (now or utc_now()).astimezone(ZoneInfo(settings.business_timezone)).date()


def get_today(settings: Annotated[Settings, Depends(get_settings)]) -> date:
    """A FastAPI dependency, so tests can set the day."""
    return business_today(settings)
