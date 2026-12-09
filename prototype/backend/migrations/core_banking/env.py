"""Alembic environment for the `core_banking` database."""

from app.db.models.core_banking import Base
from migrations._env import run_migrations

run_migrations("core_banking", Base.metadata)
