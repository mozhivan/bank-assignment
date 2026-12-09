"""DOCX for RD-06 to RD-09 (FR-071), with python-docx. Core properties take fixed dates, and the
zip is rewritten with fixed entry times, so the same content gives the same bytes (R-3). The
notice is in the page header and in a banner paragraph at the top (FR-072); a two-column table
after the title is the metadata header block."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from docx import Document as new_document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

from docgen.model import NOTICE, Document

ACCENT = RGBColor(0x8A, 0x1C, 0x1C)
ZIP_TIME = (1980, 1, 1, 0, 0, 0)  # the earliest a zip entry can carry


def _notice(paragraph, size: int) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(NOTICE)
    run.bold = True
    run.font.size = Pt(size)
    run.font.color.rgb = ACCENT


def _table(docx, rows: list[list[str]], header: bool) -> None:
    table = docx.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.text = value
            if header and r == 0:
                cell.paragraphs[0].runs[0].bold = True


def _deterministic_zip(data: bytes) -> bytes:
    """python-docx stamps each zip entry with the current time; replace it with a fixed one."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            entry = zipfile.ZipInfo(item.filename, date_time=ZIP_TIME)
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            dst.writestr(entry, src.read(item.filename))
    return out.getvalue()


def render(doc: Document, path: Path) -> None:
    docx = new_document()
    section = docx.sections[0]
    _notice(section.header.paragraphs[0], 8)
    footer = section.footer.paragraphs[0]
    footer.text = f"{doc.doc_id} · {doc.title} · Version {doc.version}"

    _notice(docx.add_paragraph(), 11)
    docx.add_heading(doc.title, level=0)
    _table(docx, [list(pair) for pair in doc.metadata()], header=False)

    for part in doc.sections:
        docx.add_heading(part.heading, level=1)
        for text in part.paragraphs:
            docx.add_paragraph(text)
        if part.table:
            _table(docx, [list(part.table.columns), *map(list, part.table.rows)], header=True)
        for bullet in part.bullets:
            docx.add_paragraph(bullet, style="List Bullet")

    props = docx.core_properties
    props.title = doc.title
    props.subject = doc.type
    props.author = props.last_modified_by = f"{doc.owner_dept} (synthetic)"
    props.identifier = doc.doc_id
    props.version = doc.version
    props.category = doc.access_level
    props.content_status = doc.status
    props.keywords = doc.doc_id
    props.comments = NOTICE
    props.created = props.modified = props.last_printed = doc.timestamp
    props.revision = 1

    buffer = io.BytesIO()
    docx.save(buffer)
    path.write_bytes(_deterministic_zip(buffer.getvalue()))
