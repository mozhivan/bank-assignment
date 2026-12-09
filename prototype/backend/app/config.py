"""Settings from the environment (plan §9.3). Every default matches `.env.example`."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# The four separate stores of NFR-005. Nothing joins across them.
DATABASES: tuple[str, ...] = ("crm", "core_banking", "knowledge", "assistant")

# prototype/docgen, copied into the image next to the app as /app/docgen (a named build
# context in docker-compose.yml): the Reference Document content and generated files.
DOCGEN_DIR = Path(__file__).resolve().parents[1] / "docgen"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    # Sign-in (FR-001, FR-006, FR-007)
    demo_password: str = "Demo@2026"
    demo_quick_signin: bool = True
    session_idle_minutes: int = 60

    # Model (FR-120 to FR-123)
    llm_provider: str = "mock"
    mock_first_token_ms: int = 300
    mock_token_delay_ms: int = 15

    # Retrieval (FR-024, FR-053)
    qa_min_similarity: float = 0.475
    retrieval_top_k: int = 5
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    # Follow-up (FR-031) and seeding (FR-104)
    upload_max_kb: int = 800
    seed_stale_days: int = 7
    # The business date, for the Digest, Follow-up and the seed (ticket 42)
    business_timezone: str = "Asia/Dubai"

    # Telemetry (NFR-006). An empty endpoint turns export off (tests).
    otel_exporter_otlp_endpoint: str = "http://aspire-dashboard:18889"
    otel_service_name: str = "rm-assistant-backend"

    # Postgres: one server, four databases (C-4)
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_app_user: str = "app_rw"
    postgres_app_password: str = "app_rw"
    postgres_job_user: str = "job_admin"
    postgres_job_password: str = "job_admin"
    # "_test" points every engine at the *_test twins (T-007).
    database_suffix: str = ""

    # Production seam (ADR-0003, ADR-0004): documented, never used by the prototype.
    foundry_project_endpoint: str = ""
    foundry_deployment: str = ""

    def database_url(self, name: str, *, admin: bool = False) -> str:
        """Async SQLAlchemy URL for one of the four stores, as the app role or the job role."""
        user, password = (
            (self.postgres_job_user, self.postgres_job_password)
            if admin
            else (self.postgres_app_user, self.postgres_app_password)
        )
        return (
            f"postgresql+asyncpg://{user}:{password}@{self.postgres_host}:{self.postgres_port}"
            f"/{name}{self.database_suffix}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
