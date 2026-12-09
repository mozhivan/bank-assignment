"""T-021: the Reference Document renderers (FR-070 to FR-075, NFR-007, R-3)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from docx import Document as open_docx
from pypdf import PdfReader

from docgen.generate import generate
from docgen.model import NOTICE, OUTPUT_DIR, load_all

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "app" / "llm" / "scripts" / "qa"


@pytest.fixture(scope="module")
def runs(tmp_path_factory) -> tuple[list[Path], list[Path]]:
    return generate(tmp_path_factory.mktemp("first")), generate(tmp_path_factory.mktemp("second"))


@pytest.fixture(scope="module")
def files(runs) -> dict[str, Path]:
    return {p.name.split("_")[0]: p for p in runs[0]}


def pdf_pages(path: Path) -> list[str]:
    return [page.extract_text() for page in PdfReader(path).pages]


def docx_text(path: Path) -> str:
    docx = open_docx(path)
    parts = [p.text for p in docx.paragraphs]
    parts += [cell.text for table in docx.tables for row in table.rows for cell in row.cells]
    return "\n".join(parts)


def plain(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def text_of(path: Path) -> str:
    if path.suffix == ".pdf":
        return "\n".join(pdf_pages(path))
    if path.suffix == ".docx":
        return docx_text(path)
    return path.read_text(encoding="utf-8")


def test_FR_070_R_3_generating_twice_gives_byte_identical_files(runs):
    first, second = runs
    assert [p.name for p in first] == [p.name for p in second]
    for a, b in zip(first, second, strict=True):
        assert a.read_bytes() == b.read_bytes(), a.name


def test_FR_071_twelve_documents_five_pdf_four_docx_three_markdown(files):
    assert sorted(files) == [f"RD-{n:02d}" for n in range(1, 13)]
    suffixes = {doc_id: path.suffix for doc_id, path in files.items()}
    assert [d for d, s in suffixes.items() if s == ".pdf"] == ["RD-01", "RD-02", "RD-03", "RD-04", "RD-05"]
    assert [d for d, s in suffixes.items() if s == ".docx"] == ["RD-06", "RD-07", "RD-08", "RD-09"]
    assert [d for d, s in suffixes.items() if s == ".md"] == ["RD-10", "RD-11", "RD-12"]


def test_FR_072_NFR_007_every_pdf_page_carries_the_notice(files):
    for doc_id in ("RD-01", "RD-02", "RD-03", "RD-04", "RD-05"):
        pages = pdf_pages(files[doc_id])
        assert pages and all(NOTICE in page for page in pages), doc_id


def test_FR_072_NFR_007_docx_and_markdown_carry_the_notice_at_the_top(files):
    for doc_id in ("RD-06", "RD-07", "RD-08", "RD-09"):
        docx = open_docx(files[doc_id])
        assert docx.sections[0].header.paragraphs[0].text == NOTICE, doc_id
        assert docx.paragraphs[0].text == NOTICE, doc_id
    for doc_id in ("RD-10", "RD-11", "RD-12"):
        body = files[doc_id].read_text(encoding="utf-8").split("---\n", 2)[2]
        assert body.lstrip().startswith(f"> **{NOTICE}**"), doc_id


def test_FR_073_every_file_carries_a_metadata_header_block(files):
    for document in load_all():
        path = files[document.doc_id]
        if path.suffix == ".md":
            front_matter = yaml.safe_load(path.read_text(encoding="utf-8").split("---\n", 2)[1])
            assert front_matter["doc_id"] == document.doc_id
            assert (front_matter["version"], front_matter["status"], front_matter["access_level"]) == (
                document.version, document.status, document.access_level)
        else:
            text = plain(text_of(path))
            for label, value in document.metadata():
                assert f"{label} {value}" in text, f"{document.doc_id}: {label}"


def test_FR_074_every_scripted_quote_survives_rendering(files):
    """The scripted answers quote the content files; the quotes must still be in the rendered
    text once whitespace is collapsed, or ingestion could never find them (T-022)."""
    texts = {doc_id: plain(text_of(path)) for doc_id, path in files.items()}
    for script_path in sorted(SCRIPTS_DIR.glob("PQ-*.yaml")):
        script = yaml.safe_load(script_path.read_text(encoding="utf-8"))
        for sentences in script.get("answers", {}).values():
            for sentence in sentences:
                cite = sentence["cite"]
                assert plain(cite["quote"]) in texts[cite["doc_id"]], f"{script['id']}: {cite['quote']!r}"


def test_FR_075_committed_output_matches_the_content(runs):
    """`docgen/output/` is committed (FR-075). It must be what `make docs` gives today."""
    generated = {p.name: p.read_bytes() for p in runs[0]}
    committed = {p.name: p.read_bytes() for p in sorted(OUTPUT_DIR.glob("RD-*"))}
    assert sorted(committed) == sorted(generated), "run `make docs` and commit docgen/output/"
    for name, data in generated.items():
        assert committed[name] == data, f"{name} is stale: run `make docs`"
