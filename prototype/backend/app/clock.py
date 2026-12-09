"""Today's date for features that work "as of today" (the Digest, the default meeting date).
A FastAPI dependency, so tests can set the day."""

from __future__ import annotations

from datetime import UTC, date, datetime


def get_today() -> date:
    """Today in the backend's clock (UTC in the container)."""
    return datetime.now(UTC).date()
