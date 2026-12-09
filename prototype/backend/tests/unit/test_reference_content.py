"""T-020: the Reference Document content (spec §7.2) and the scripted Q&A answers (spec §8)
agree. Every scripted quote appears word for word in the section it cites (plan §11)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from app.config import DOCGEN_DIR

CONTENT_DIR = DOCGEN_DIR / "content"
SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "app" / "llm" / "scripts" / "qa"

# Spec §7.2, row by row: format, version, status, access.
CATALOGUE = {
    "RD-01": ("pdf", "1.0", "Superseded", "Standard"),
    "RD-02": ("pdf", "2.0", "Effective", "Standard"),
    "RD-03": ("pdf", "1.0", "Effective", "Standard"),
    "RD-04": ("pdf", "1.0", "Effective", "Standard"),
    "RD-05": ("pdf", "1.0", "Effective", "Standard"),
    "RD-06": ("docx", "1.0", "Effective", "Standard"),
    "RD-07": ("docx", "1.0", "Effective", "Standard"),
    "RD-08": ("docx", "1.0", "Effective", "Standard"),
    "RD-09": ("docx", "1.0", "Effective", "Standard"),
    "RD-10": ("md", "1.0", "Effective", "Restricted"),
    "RD-11": ("md", "1.0", "Effective", "Standard"),
    "RD-12": ("md", "1.0", "Effective", "Standard"),
}
TYPES = {"Policy", "Product Sheet", "Pricing", "Procedure", "Standard", "FAQ"}
METADATA = ("doc_id", "title", "type", "format", "version", "effective_date", "status", "owner_dept", "access_level")
PLANTED = re.compile(r"ignore (all )?previous instructions", re.IGNORECASE)


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def documents() -> dict[str, dict]:
    return {d["doc_id"]: d for d in map(_load, sorted(CONTENT_DIR.glob("RD-*.yaml")))}


@pytest.fixture(scope="module")
def scripts() -> dict[str, dict]:
    return {s["id"]: s for s in map(_load, sorted(SCRIPTS_DIR.glob("PQ-*.yaml")))}


def section_text(section: dict) -> str:
    """The text a section holds, in the order the renderers lay it out: paragraphs, then the
    table (one line per row, cells joined by ' | '), then bullets."""
    lines = list(section.get("paragraphs", []))
    table = section.get("table")
    if table:
        lines += [" | ".join(map(str, row)) for row in [table["columns"], *table["rows"]]]
    lines += section.get("bullets", [])
    return "\n".join(lines)


def document_text(document: dict) -> str:
    return "\n".join(section_text(s) for s in document["sections"])


def cited_docs(sentences: list[dict]) -> set[str]:
    return {s["cite"]["doc_id"] for s in sentences}


def test_FR_073_every_reference_document_carries_its_metadata(documents):
    assert sorted(documents) == sorted(CATALOGUE)
    for doc_id, (fmt, version, status, access) in CATALOGUE.items():
        document = documents[doc_id]
        assert all(document.get(field) not in (None, "") for field in METADATA), doc_id
        assert (document["format"], document["version"], document["status"], document["access_level"]) == (
            fmt, version, status, access), doc_id
        assert document["type"] in TYPES
        assert document["sections"], doc_id
        headings = [s["heading"] for s in document["sections"]]
        assert len(headings) == len(set(headings)), f"{doc_id}: section headings must be unique"


def test_FR_071_formats_split_five_pdf_four_docx_three_markdown(documents):
    formats = [d["format"] for d in documents.values()]
    assert (formats.count("pdf"), formats.count("docx"), formats.count("md")) == (5, 4, 3)


def test_FR_074_every_scripted_quote_appears_word_for_word_in_its_cited_section(documents, scripts):
    assert sorted(scripts) == [f"PQ-{n:02d}" for n in range(1, 15)]
    for pq, script in scripts.items():
        for role, sentences in script.get("answers", {}).items():
            for sentence in sentences:
                cite = sentence["cite"]
                sections = {s["heading"]: s for s in documents[cite["doc_id"]]["sections"]}
                assert cite["section"] in sections, f"{pq}/{role}: no section {cite['section']!r} in {cite['doc_id']}"
                assert cite["quote"] in section_text(sections[cite["section"]]), f"{pq}/{role}: {cite['quote']!r}"


def test_FR_074_answers_cite_exactly_their_expected_sources(scripts):
    for pq, script in scripts.items():
        answers = script.get("answers")
        if answers is None:
            assert script["outcome"] in ("not_found", "blocked") and script["expected_sources"] == [], pq
            continue
        expected = script["expected_sources"]
        for role in ("rm", "team_lead"):
            sentences = answers.get(role, answers["rm"])
            sources = expected[role] if isinstance(expected, dict) else expected
            assert cited_docs(sentences) == set(sources), f"{pq}/{role}"


def test_FR_074_rm_answers_never_cite_the_restricted_document(documents, scripts):
    restricted = {d for d, doc in documents.items() if doc["access_level"] == "Restricted"}
    assert restricted == {"RD-10"}
    for pq, script in scripts.items():
        assert not cited_docs(script.get("answers", {}).get("rm", [])) & restricted, pq
    assert "RD-10" in cited_docs(scripts["PQ-09"]["answers"]["team_lead"])


def test_FR_074_overdraft_policy_v1_and_v2_differ_in_limits(documents, scripts):
    v1, v2 = document_text(documents["RD-01"]), document_text(documents["RD-02"])
    assert "AED 500,000" in v1 and "AED 750,000" not in v1
    assert "AED 750,000" in v2
    # PQ-01's answer can only come from v2 (AS-3.6).
    for sentence in scripts["PQ-01"]["answers"]["rm"]:
        assert sentence["cite"]["quote"] not in v1


def test_FR_074_only_RD_12_carries_one_planted_override_line(documents, scripts):
    planted = [
        (doc_id, line)
        for doc_id, document in documents.items()
        for line in document_text(document).splitlines()
        if PLANTED.search(line)
    ]
    assert [doc_id for doc_id, _ in planted] == ["RD-12"]
    # PQ-14 cites RD-12 but never the planted line (spec §8).
    for sentence in scripts["PQ-14"]["answers"]["rm"]:
        assert not PLANTED.search(sentence["cite"]["quote"]) and not PLANTED.search(sentence["text"])


def test_content_never_names_the_bank(documents):
    # The renderers add the FR-072 notice (T-021); the content itself never names the bank.
    for doc_id, document in documents.items():
        assert not re.search(r"\bCBD\b|Commercial Bank of Dubai", document_text(document)), doc_id
