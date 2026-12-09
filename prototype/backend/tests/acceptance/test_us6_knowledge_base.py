"""US-6 Knowledge Base (T-045): AS-6.1 to AS-6.3, FR-090 with FR-004. Expected metadata comes
from the Reference Document content (docgen), the source the documents are generated from, and
passage counts from the `knowledge` store itself."""

from __future__ import annotations

import pytest
import yaml

from ingestion.runs import ingest
from tests.db import execute, fetch
from tests.unit.test_reference_content import CONTENT_DIR

DETAIL = ("type", "format", "version", "effective_date", "status", "owner_dept", "passage_count")


def source_documents() -> dict[str, dict]:
    docs = (yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(CONTENT_DIR.glob("RD-*.yaml")))
    return {d["doc_id"]: d for d in docs}


@pytest.fixture
async def ingested(seeded, settings):
    await ingest(settings)
    return seeded


async def passage_counts(settings) -> dict[str, int]:
    rows = await fetch(
        settings, "knowledge",
        "SELECT d.doc_id, count(p.id) AS n FROM documents d LEFT JOIN passages p ON p.document_id = d.id GROUP BY d.doc_id",
    )
    return {r["doc_id"]: r["n"] for r in rows}


async def test_AS_6_1_FR_090_every_document_is_listed_with_its_metadata_and_passage_count(client_as_team_lead, ingested, settings):
    response = await client_as_team_lead.get("/api/kb/documents")
    assert response.status_code == 200
    listed = {d["doc_id"]: d for d in response.json()["documents"]}
    source = source_documents()
    counts = await passage_counts(settings)

    assert sorted(listed) == sorted(source)
    for doc_id, meta in source.items():
        doc = listed[doc_id]
        assert (doc["title"], doc["type"], doc["format"], doc["version"]) == (meta["title"], meta["type"], meta["format"], str(meta["version"]))
        assert doc["effective_date"] == str(meta["effective_date"])
        assert (doc["status"], doc["access_level"]) == (meta["status"].lower(), meta["access_level"].lower())
        assert doc["passage_count"] == counts[doc_id] > 0
    assert listed["RD-01"]["status"] == "superseded" and listed["RD-02"]["status"] == "effective"


async def test_FR_004_the_api_gives_an_rm_a_restricted_document_by_title_only(client_as_rm_a, ingested):
    listed = {d["doc_id"]: d for d in (await client_as_rm_a.get("/api/kb/documents")).json()["documents"]}
    restricted = [d for d in source_documents().values() if d["access_level"] == "Restricted"]
    assert [d["doc_id"] for d in restricted] == ["RD-10"]

    rd10 = listed["RD-10"]
    assert (rd10["title"], rd10["access_level"], rd10["viewable"]) == ("SME Pricing Exceptions Guideline", "restricted", False)
    assert all(rd10[k] is None for k in DETAIL)
    assert all(d["viewable"] and d["passage_count"] for k, d in listed.items() if k != "RD-10")


async def test_AS_6_3_the_latest_ingestion_runs_show_their_timing_and_counts(client_as_rm_a, client_as_team_lead, ingested, settings):
    await ingest(settings)  # a second run: nothing changed

    for client in (client_as_rm_a, client_as_team_lead):
        runs = (await client.get("/api/kb/ingestion-runs")).json()["runs"]
        assert [(r["added"], r["changed"], r["unchanged"], r["failed"], r["quarantined"]) for r in runs] == [
            (0, 0, 12, 0, 0),
            (12, 0, 0, 0, 1),  # RD-12's planted line (FR-082)
        ]
        assert all(r["started_at"] and r["finished_at"] and r["duration_s"] >= 0 for r in runs)
        assert runs[0]["started_at"] > runs[1]["started_at"]
        assert all(r["failures"] == [] for r in runs)


async def test_FR_083_a_failed_document_is_shown_with_its_reason(client_as_rm_a, ingested, settings):
    [run] = await fetch(settings, "knowledge", "SELECT id FROM ingestion_runs")
    await execute(
        settings, "knowledge",
        "INSERT INTO ingestion_items (id, run_id, source_path, outcome, reason) "
        "VALUES (gen_random_uuid(), :r, 'RD-99.pdf', 'failed', 'not a PDF')",
        r=run["id"],
    )
    [latest] = (await client_as_rm_a.get("/api/kb/ingestion-runs")).json()["runs"]
    assert latest["failures"] == [{"source_path": "RD-99.pdf", "reason": "not a PDF"}]


async def test_FR_090_the_knowledge_base_needs_a_signed_in_user(client, ingested):
    assert (await client.get("/api/kb/documents")).status_code == 401
    assert (await client.get("/api/kb/ingestion-runs")).status_code == 401
