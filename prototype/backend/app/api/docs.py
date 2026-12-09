"""API docs at /api/docs with Swagger UI served from the image, not a CDN (NFR-001).

The Dockerfile's `swagger` stage puts `swagger-ui-dist` into SWAGGER_UI_DIR at build time.
Without that folder (running outside the image) FastAPI's default page is used instead,
which loads Swagger UI from a CDN.
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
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
