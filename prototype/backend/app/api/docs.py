"""API docs at /api/docs with Swagger UI served from the image, not a CDN (NFR-001).

The Dockerfile's `swagger` stage puts `swagger-ui-dist` into SWAGGER_UI_DIR at build time.
Without that folder (running outside the image) FastAPI's default page is used instead,
which loads Swagger UI from a CDN.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

DOCS_URL = "/api/docs"
OPENAPI_URL = "/api/openapi.json"
ASSETS_URL = "/api/docs/assets"
SWAGGER_UI_DIR = Path(os.environ.get("SWAGGER_UI_DIR", "/app/static/swagger-ui"))


def local_swagger_ui_available() -> bool:
    return (SWAGGER_UI_DIR / "swagger-ui-bundle.js").is_file()


def install_docs(app: FastAPI) -> None:
    """Call with an app created with docs_url=None when local assets are available."""
    app.mount(ASSETS_URL, StaticFiles(directory=SWAGGER_UI_DIR), name="swagger-ui")

    @app.get(DOCS_URL, include_in_schema=False)
    async def swagger_ui() -> HTMLResponse:
        return get_swagger_ui_html(
            openapi_url=OPENAPI_URL,
            title=f"{app.title} · docs",
            swagger_js_url=f"{ASSETS_URL}/swagger-ui-bundle.js",
            swagger_css_url=f"{ASSETS_URL}/swagger-ui.css",
            swagger_favicon_url=f"{ASSETS_URL}/favicon-32x32.png",
        )


def install_openapi(app: FastAPI) -> None:
    """The app's OpenAPI schema plus the Q&A stream's event schemas, which no route's response
    model can name (ticket 48). The frontend's types are generated from this schema."""
    from app.api.qa import qa_event_schemas

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            schema = get_openapi(title=app.title, version=app.version, routes=app.routes)
            schema.setdefault("components", {}).setdefault("schemas", {}).update(qa_event_schemas())
            app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = openapi  # type: ignore[method-assign]
