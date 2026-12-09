"""Markdown for RD-10 to RD-12 (FR-071), from a Jinja2 template. The YAML front matter is the
metadata header block; the notice opens and closes the file (FR-072)."""

from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from docgen.model import HERE, METADATA_LABELS, NOTICE, Document

_ENV = Environment(
    loader=FileSystemLoader(HERE / "templates"),
    undefined=StrictUndefined,
    keep_trailing_newline=True,
    autoescape=False,  # Markdown, not HTML  # noqa: S701
)


def render(doc: Document, path: Path) -> None:
    # JSON strings are valid YAML scalars, so titles with ':' stay one value.
    front_matter = [(key, json.dumps(str(getattr(doc, key)))) for key, _ in METADATA_LABELS]
    front_matter.append(("notice", json.dumps(NOTICE)))
    text = _ENV.get_template("document.md.j2").render(doc=doc, notice=NOTICE, front_matter=front_matter)
    path.write_text(text, encoding="utf-8", newline="\n")
