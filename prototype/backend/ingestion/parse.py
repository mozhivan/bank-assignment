"""Stage 2: PDF (pypdf page text), DOCX (python-docx paragraphs and heading styles) and Markdown
(markdown-it tokens) into one shape, `ParsedDoc`: metadata plus sections with a heading path.
Each section's text is a list of paragraphs. The FR-072 notice, page headers and footers, the
title and the metadata block are left out."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from docx import Document as open_docx
from docx.table import Table as DocxTable
from markdown_it import MarkdownIt
from pypdf import PdfReader

from ingestion import metadata
from ingestion.discover import SourceFile
from ingestion.metadata import DocMeta

NOTICE = "SYNTHETIC: FOR DEMONSTRATION ONLY. NOT A CBD POLICY OR OFFER."
_PDF_HEADING = re.compile(r"^\d+(\.\d+)*\.\s+\S.{0,80}$")
_PDF_FOOTER = re.compile(r"^RD-\d+ · .+ · Version \S+(\s+Page \d+)?$|^Page \d+$")
_BULLET = re.compile(r"^[\x7f•▪\-–]\s+")
_SENTENCE_END = (".", ":", "?", "!")


class ParseError(ValueError):
    pass


@dataclass
class ParsedSection:
    path: tuple[str, ...]
    paragraphs: list[str] = field(default_factory=list)

    @property
    def section_path(self) -> str:
        return " > ".join(self.path)


@dataclass
class ParsedDoc:
    meta: DocMeta
    sections: list[ParsedSection]


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", text)).strip()


def _meta(header_text: str, name: str) -> DocMeta:
    return metadata.from_header_text(header_text) or metadata.from_filename(name)


# ------------------------------------------------------------------ PDF


def _pdf_paragraphs(lines: list[str]) -> list[str]:
    """Rejoin wrapped lines: a paragraph ends at a line ending a sentence, and a bullet starts one."""
    paragraphs: list[str] = []
    current: list[str] = []
    for line in lines:
        if _BULLET.match(line) and current:
            paragraphs.append(" ".join(current))
            current = []
        current.append(_BULLET.sub("", line))
        if line.endswith(_SENTENCE_END):
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return [_clean(p) for p in paragraphs if _clean(p)]


def parse_pdf(path: Path) -> ParsedDoc:
    lines = []
    for page in PdfReader(path).pages:
        for line in (page.extract_text() or "").splitlines():
            line = line.strip()
            if line and line != NOTICE and not _PDF_FOOTER.match(line):
                lines.append(line)
    preamble: list[str] = []
    sections: list[tuple[str, list[str]]] = []
    for line in lines:
        if _PDF_HEADING.match(line) and not line.endswith("."):
            sections.append((_clean(line), []))
        elif sections:
            sections[-1][1].append(line)
        else:
            preamble.append(line)
    return ParsedDoc(
        _meta("\n".join(preamble), path.name),
        [ParsedSection((heading,), _pdf_paragraphs(body)) for heading, body in sections],
    )


# ------------------------------------------------------------------ DOCX


def _table_lines(table: DocxTable) -> list[str]:
    return [" | ".join(_clean(cell.text) for cell in row.cells) for row in table.rows]


def parse_docx(path: Path) -> ParsedDoc:
    docx = open_docx(str(path))
    header_text: list[str] = []
    sections: list[ParsedSection] = []
    stack: list[str] = []
    for block in docx.iter_inner_content():
        if isinstance(block, DocxTable):
            lines = _table_lines(block)
            (sections[-1].paragraphs.extend(lines) if sections else header_text.extend(lines))
            continue
        text, style = _clean(block.text), (block.style.name if block.style is not None else "")
        if not text or text == NOTICE or style == "Title":
            continue
        if style.startswith("Heading "):
            level = int(style.split()[-1]) if style.split()[-1].isdigit() else 1
            stack = [*stack[: level - 1], text]
            sections.append(ParsedSection(tuple(stack)))
        elif sections:
            sections[-1].paragraphs.append(text)
        else:
            header_text.append(text)
    return ParsedDoc(_meta("\n".join(header_text), path.name), sections)


# ------------------------------------------------------------------ Markdown

_MD = MarkdownIt("commonmark").enable("table")


def _inline_text(token) -> str:
    return _clean("".join(child.content for child in token.children or [] if child.type in ("text", "code_inline")))


def parse_md(path: Path) -> ParsedDoc:
    source = path.read_text(encoding="utf-8")
    front_matter: dict = {}
    if source.startswith("---\n"):
        _, raw, source = source.split("---\n", 2)
        front_matter = yaml.safe_load(raw) or {}
    tokens = _MD.parse(source)
    sections: list[ParsedSection] = []
    stack: list[str] = []
    row: list[str] = []
    in_quote = 0
    for i, token in enumerate(tokens):
        if token.type == "blockquote_open":
            in_quote += 1
        elif token.type == "blockquote_close":
            in_quote -= 1
        elif token.type == "heading_open":
            level = int(token.tag[1])
            text = _inline_text(tokens[i + 1])
            if level == 1:  # the title
                continue
            stack = [*stack[: level - 2], text]
            sections.append(ParsedSection(tuple(stack)))
        elif token.type == "tr_open":
            row = []
        elif token.type == "tr_close" and sections:
            sections[-1].paragraphs.append(" | ".join(row))
        elif token.type == "inline" and sections and not in_quote:
            parent = tokens[i - 1].type
            if parent in ("th_open", "td_open"):
                row.append(_inline_text(token))
            elif parent == "paragraph_open":
                text = _inline_text(token)
                if text and text != NOTICE:
                    sections[-1].paragraphs.append(text)
    meta = metadata.from_mapping(front_matter) or metadata.from_filename(path.name)
    return ParsedDoc(meta, sections)


PARSERS = {"pdf": parse_pdf, "docx": parse_docx, "md": parse_md}


def parse(source: SourceFile) -> ParsedDoc:
    try:
        parsed = PARSERS[source.format](source.path)
    except (ParseError, metadata.MetadataError):
        raise
    except Exception as error:  # any library failure on a broken file is a parse failure (FR-083)
        raise ParseError(f"cannot read {source.format.upper()}: {type(error).__name__}: {error}") from error
    parsed.sections = [s for s in parsed.sections if s.paragraphs]
    if not parsed.sections:
        raise ParseError("no sections with text found")
    return parsed
