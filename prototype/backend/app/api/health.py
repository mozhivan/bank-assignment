"""GET /api/health: liveness plus a check of each of the four databases (plan §7)."""

from __future__ import annotations

import asyncio
from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import DATABASES
from app.db.engines import Databases

router = APIRouter(tags=["health"])

PING_TIMEOUT_S = 3.0


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    databases: dict[str, str]


async def _check(databases: Databases, name: str) -> str:
    try:
        await asyncio.wait_for(databases.ping(name), PING_TIMEOUT_S)
        return "ok"
    except Exception as exc:  # any failure is reported, not raised
        return f"error: {type(exc).__name__}"


@router.get("/health", response_model=Health, responses={503: {"model": Health}})
async def health(request: Request) -> JSONResponse:
    databases: Databases = request.app.state.databases
    results = await asyncio.gather(*(_check(databases, name) for name in DATABASES))
    checks = dict(zip(DATABASES, results, strict=True))
    ok = all(r == "ok" for r in results)
    body = Health(status="ok" if ok else "degraded", databases=checks)
    return JSONResponse(status_code=200 if ok else 503, content=body.model_dump())
