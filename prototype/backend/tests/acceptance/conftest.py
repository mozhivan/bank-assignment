"""Fixtures shared by the acceptance tests."""

from __future__ import annotations

import pytest

from ingestion.runs import ingest


@pytest.fixture
async def ingested(seeded, settings):
    """The seeded databases with the Reference Documents ingested."""
    await ingest(settings)
    return seeded
