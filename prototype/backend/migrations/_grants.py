"""Grants for the backend's runtime role, used by the migrations that create tables."""

from __future__ import annotations

from alembic import op

from app.config import get_settings


def grant_to_app(privileges: str, *tables: str) -> None:
    """GRANT <privileges> ON <tables> TO the app role (POSTGRES_APP_USER, default app_rw)."""
    role = get_settings().postgres_app_user.replace('"', '""')
    op.execute(f'GRANT {privileges} ON {", ".join(tables)} TO "{role}"')
