"""Alembic environment for the `assistant` database."""

from app.db.models.assistant import Base
from migrations._env import run_migrations

run_migrations("assistant", Base.metadata)
