"""FastAPI application: routers under /api, one engine per database, telemetry, error shape.

Served as a factory (`uvicorn app.main:create_app --factory`), so importing this module has no
side effects and tests build their own app.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import auth, customers, digest, docs, drafts, followup, health, kb, outbox, qa, traces
from app.config import Settings, get_settings
from app.db.engines import Databases
from app.errors import install_error_handlers
from app.followup.reconcile import reconcile_batches
from app.llm.factory import create_chat_client
from app.llm.mock_scripts import MOCK_SCRIPTS
from app.tracing.otel import setup_telemetry, shutdown_telemetry


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    databases = Databases(settings)  # engines connect lazily, on first use

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        await reconcile_batches(databases)  # finish any Follow-up batch a stop left half done (FR-042)
        yield
        await databases.dispose()
        shutdown_telemetry()

    app = FastAPI(
        title="SME RM Assistant API",
        version="0.1.0",
        # Swagger UI from the image when it's there (NFR-001), else FastAPI's CDN-based page.
        docs_url=None if docs.local_swagger_ui_available() else docs.DOCS_URL,
        openapi_url=docs.OPENAPI_URL,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.databases = databases
    app.state.chat_client = create_chat_client(settings, MOCK_SCRIPTS)

    install_error_handlers(app)
    if docs.local_swagger_ui_available():
        docs.install_docs(app)
    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(customers.router, prefix="/api")
    app.include_router(traces.router, prefix="/api")
    app.include_router(digest.router, prefix="/api")
    app.include_router(qa.router, prefix="/api")
    app.include_router(followup.router, prefix="/api")
    app.include_router(drafts.router, prefix="/api")
    app.include_router(outbox.router, prefix="/api")
    app.include_router(kb.router, prefix="/api")
    docs.install_openapi(app)
    setup_telemetry(app, settings, databases)
    return app

