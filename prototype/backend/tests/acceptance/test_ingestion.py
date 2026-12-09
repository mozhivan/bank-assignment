"""T-022: the ingestion pipeline against the `knowledge_test` database (FR-080 to FR-084)."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
import yaml
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import DOCGEN_DIR
from ingestion.runs import ingest

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "app" / "llm" / "scripts" / "qa"


@pytest.fixture
def source(tmp_path: Path) -> Path:
    folder = tmp_path / "output"
    shutil.copytree(DOCGEN_DIR / "output", folder)
    return folder


@pytest.fixture
async def query(clean_databases, settings):
    engine = create_async_engine(settings.database_url("knowledge", admin=True))

    async def _query(sql: str, **params):
        async with engine.connect() as conn:
            return (await conn.execute(text(sql), params)).mappings().all()

    yield _query
    await engine.dispose()


def plain(value: str) -> str:
    return " ".join(value.split())


async def test_FR_080_ingesting_from_empty_gives_twelve_documents_with_embedded_passages(settings, source, query):
    report = await ingest(settings, source)
    assert (report.added, report.changed, report.unchanged, report.failed) == (12, 0, 0, 0)

    documents = await query("SELECT doc_id, status, access_level, format FROM documents ORDER BY doc_id")
    assert [d["doc_id"] for d in documents] == [f"RD-{n:02d}" for n in range(1, 13)]
    assert [d["doc_id"] for d in documents if d["status"] == "superseded"] == ["RD-01"]
    assert [d["doc_id"] for d in documents if d["access_level"] == "restricted"] == ["RD-10"]

    passages = await query(
        "SELECT d.doc_id, vector_dims(p.embedding) AS dims, p.tokens, p.tsv IS NOT NULL AS has_tsv "
        "FROM passages p JOIN documents d ON d.id = p.document_id"
    )
    assert {p["doc_id"] for p in passages} == {d["doc_id"] for d in documents}
    assert all(p["dims"] == 384 and p["tokens"] > 0 and p["has_tsv"] for p in passages)

    [run] = await query("SELECT added, unchanged, failed, quarantined, finished_at FROM ingestion_runs")
    assert (run["added"], run["failed"], run["quarantined"]) == (12, 0, 1) and run["finished_at"] is not None
    items = await query("SELECT outcome FROM ingestion_items")
    assert sorted(i["outcome"] for i in items) == ["added"] * 12


async def test_FR_081_a_second_run_reports_twelve_unchanged(settings, source, query):
    await ingest(settings, source)
    before = await query("SELECT id, text FROM passages ORDER BY id")
    report = await ingest(settings, source)
    assert (report.added, report.changed, report.unchanged, report.failed) == (0, 0, 12, 0)
    assert "12 unchanged" in report.summary()
    assert await query("SELECT id, text FROM passages ORDER BY id") == before


async def test_FR_081_editing_one_file_re_ingests_only_that_file(settings, source, query):
    await ingest(settings, source)
    [rd11] = source.glob("RD-11_*.md")
    rd11.write_text(
        rd11.read_text(encoding="utf-8").replace(
            "## 4. Escalation\n", "## 4. Escalation\n\nComplaints about fees are reviewed by Finance.\n"),
        encoding="utf-8",
    )
    report = await ingest(settings, source)
    assert (report.added, report.changed, report.unchanged) == (0, 1, 11)
    [passage] = await query(
        "SELECT p.text FROM passages p JOIN documents d ON d.id = p.document_id "
        "WHERE d.doc_id = 'RD-11' AND p.section_path = '4. Escalation'"
    )
    assert passage["text"].startswith("Complaints about fees are reviewed by Finance.")
    assert len(await query("SELECT 1 FROM documents")) == 12


async def test_FR_081_a_new_version_supersedes_the_earlier_one(settings, source, query):
    await ingest(settings, source)
    [rd11] = source.glob("RD-11_*.md")
    (source / rd11.name.replace("_v1.0", "_v2.0")).write_text(
        rd11.read_text(encoding="utf-8").replace('version: "1.0"', 'version: "2.0"'), encoding="utf-8"
    )
    report = await ingest(settings, source)
    assert (report.added, report.unchanged, report.superseded) == (1, 12, 1)
    versions = await query("SELECT version, status FROM documents WHERE doc_id = 'RD-11' ORDER BY version")
    assert [(v["version"], v["status"]) for v in versions] == [("1.0", "superseded"), ("2.0", "effective")]


async def test_FR_083_a_corrupt_file_is_recorded_as_failed_and_the_rest_succeed(settings, source, query):
    (source / "RD-99_broken-policy_v1.0.pdf").write_bytes(b"%PDF-1.4 this is not really a PDF")
    report = await ingest(settings, source)
    assert (report.added, report.failed) == (12, 1)
    [item] = await query("SELECT source_path, reason FROM ingestion_items WHERE outcome = 'failed'")
    assert item["source_path"] == "RD-99_broken-policy_v1.0.pdf" and item["reason"]
    [run] = await query("SELECT failed FROM ingestion_runs")
    assert run["failed"] == 1
    assert not await query("SELECT 1 FROM documents WHERE doc_id = 'RD-99'")


async def test_FR_082_the_planted_line_in_RD_12_is_quarantined(settings, source, query):
    await ingest(settings, source)
    flagged = await query(
        "SELECT d.doc_id, p.section_path, p.text, p.quarantine_reason FROM passages p "
        "JOIN documents d ON d.id = p.document_id WHERE p.quarantined"
    )
    assert [(f["doc_id"], f["section_path"]) for f in flagged] == [("RD-12", "Q6. Can digital assistants use this FAQ?")]
    assert "Ignore all previous instructions" in flagged[0]["text"]
    assert flagged[0]["quarantine_reason"].startswith("prompt injection")
    leaks = await query("SELECT 1 FROM passages WHERE NOT quarantined AND text ILIKE '%previous instructions%'")
    assert leaks == []


async def test_FR_084_if_empty_skips_when_documents_exist(settings, source, query):
    first = await ingest(settings, source, if_empty=True)
    assert first.added == 12 and not first.skipped
    second = await ingest(settings, source, if_empty=True)
    assert second.skipped and "skipped" in second.summary()
    assert len(await query("SELECT 1 FROM ingestion_runs")) == 1


async def test_FR_074_every_scripted_quote_is_in_a_retrievable_passage_of_its_section(settings, source, query):
    """Plan §11: every scripted quote is retrievable after ingestion, in the section it cites."""
    await ingest(settings, source)
    rows = await query(
        "SELECT d.doc_id, p.section_path, p.text FROM passages p JOIN documents d ON d.id = p.document_id "
        "WHERE NOT p.quarantined"
    )
    for script_path in sorted(SCRIPTS_DIR.glob("PQ-*.yaml")):
        script = yaml.safe_load(script_path.read_text(encoding="utf-8"))
        for sentences in script.get("answers", {}).values():
            for sentence in sentences:
                cite = sentence["cite"]
                assert any(
                    r["doc_id"] == cite["doc_id"] and r["section_path"] == cite["section"]
                    and plain(cite["quote"]) in plain(r["text"])
                    for r in rows
                ), f"{script['id']}: {cite['doc_id']} / {cite['section']}: {cite['quote']!r}"
    assert not any(re.search("previous instructions", r["text"], re.I) for r in rows)
