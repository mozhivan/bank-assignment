"""Alembic environment for the `knowledge` database."""

from app.db.models.knowledge import Base
from migrations._env import run_migrations

run_migrations("knowledge", Base.metadata)
