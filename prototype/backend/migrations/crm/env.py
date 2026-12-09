"""Alembic environment for the `crm` database."""

from app.db.models.crm import Base
from migrations._env import run_migrations

run_migrations("crm", Base.metadata)
