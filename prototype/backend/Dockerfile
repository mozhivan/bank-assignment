# syntax=docker/dockerfile:1
# Backend image (plan §9.1): base → models → runtime → test.
# Everything the backend needs at runtime, including the embedding model, is baked in here,
# so the running container makes no outbound calls (NFR-001).

ARG PYTHON_IMAGE=python:3.12-slim-trixie

# --- base: locked dependencies only, so source edits don't reinstall them
FROM ghcr.io/astral-sh/uv:0.13.13-python3.12-trixie-slim AS base
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# --- models: the fastembed model, downloaded at build time into its own cached layer (plan R-2)
FROM base AS models
ARG EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
ENV FASTEMBED_CACHE_PATH=/models
RUN /opt/venv/bin/python -c "import sys; from fastembed import TextEmbedding; TextEmbedding(sys.argv[1])" "$EMBEDDING_MODEL"

# --- swagger: Swagger UI for /api/docs, from npm at build time and checked against its
# published integrity hash, so the docs page loads nothing from a CDN (NFR-001)
FROM base AS swagger
ARG SWAGGER_UI_VERSION=5.36.0
ARG SWAGGER_UI_INTEGRITY=sha512-Lt6/Kb0gXmLdiabLhvso4VdJP9V7qJWB0zh0gzeXUV3+CMOTzMmvpJRSXN7EAjfwixwmoi9ezDbLHiexC7lA9A==
RUN python - <<'EOF'
import base64, hashlib, io, os, tarfile, urllib.request
version, integrity = os.environ["SWAGGER_UI_VERSION"], os.environ["SWAGGER_UI_INTEGRITY"]
url = f"https://registry.npmjs.org/swagger-ui-dist/-/swagger-ui-dist-{version}.tgz"
data = urllib.request.urlopen(url, timeout=60).read()
actual = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()
assert actual == integrity, f"swagger-ui-dist {version}: integrity mismatch"
os.makedirs("/swagger-ui")
with tarfile.open(fileobj=io.BytesIO(data)) as tar:
    for name in ("swagger-ui-bundle.js", "swagger-ui.css", "favicon-32x32.png", "LICENSE"):
        with open(f"/swagger-ui/{name}", "wb") as out:
            out.write(tar.extractfile(f"package/{name}").read())
EOF

# --- runtime: the API server
FROM ${PYTHON_IMAGE} AS runtime
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FASTEMBED_CACHE_PATH=/models \
    HF_HUB_OFFLINE=1
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY --from=base /opt/venv /opt/venv
COPY --from=models --chown=app:app /models /models
COPY --from=swagger /swagger-ui /app/static/swagger-ui
COPY alembic.ini ./
COPY app ./app
COPY migrations ./migrations
COPY jobs ./jobs
COPY ingestion ./ingestion
COPY seed ./seed
COPY eval ./eval
# prototype/docgen arrives as the named build context "docgen" (docker-compose.yml). Owned by
# app, so bootstrap can generate the documents if output/ is ever missing.
COPY --from=docgen --chown=app:app . ./docgen
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]

# --- test: runtime plus the dev dependency group; runs pytest
FROM runtime AS test
USER root
COPY --from=base /usr/local/bin/uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    UV_PROJECT_ENVIRONMENT=/opt/venv UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy \
    uv sync --frozen --no-install-project
COPY . .
USER app
CMD ["pytest"]
