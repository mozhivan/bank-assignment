"""The content files (`content/RD-xx.yaml`) as typed objects, shared by the three renderers."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, time
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
CONTENT_DIR = HERE / "content"
OUTPUT_DIR = HERE / "output"

# FR-072, word for word.
NOTICE = "SYNTHETIC: FOR DEMONSTRATION ONLY. NOT A CBD POLICY OR OFFER."

EXTENSIONS = {"pdf": "pdf", "docx": "docx", "md": "md"}

# The metadata header block every file carries (plan §5.10, stage 2), in this order.
METADATA_LABELS = (
    ("doc_id", "Document ID"),
    ("title", "Title"),
    ("type", "Type"),
    ("version", "Version"),
    ("effective_date", "Effective date"),
    ("status", "Status"),
    ("owner_dept", "Owner department"),
    ("access_level", "Access level"),
)


@dataclass(frozen=True)
class Table:
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Section:
    """Laid out in a fixed order by every renderer: paragraphs, then the table, then bullets."""

    heading: str
    paragraphs: tuple[str, ...] = ()
    table: Table | None = None
    bullets: tuple[str, ...] = ()


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    type: str
    format: str
    version: str
    effective_date: date
    status: str
    owner_dept: str
    access_level: str
    sections: tuple[Section, ...] = field(default=())

    @property
    def filename(self) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", self.title.lower()).strip("-")
        return f"{self.doc_id}_{slug}_v{self.version}.{EXTENSIONS[self.format]}"

    @property
    def timestamp(self) -> datetime:
        """The fixed creation time written into file properties: midnight on the effective date."""
        return datetime.combine(self.effective_date, time())

    def metadata(self) -> list[tuple[str, str]]:
        return [(label, str(getattr(self, key))) for key, label in METADATA_LABELS]


def _section(raw: dict) -> Section:
    table = raw.get("table")
    return Section(
        heading=raw["heading"],
        paragraphs=tuple(raw.get("paragraphs", ())),
        table=Table(tuple(map(str, table["columns"])), tuple(tuple(map(str, r)) for r in table["rows"]))
        if table
        else None,
        bullets=tuple(raw.get("bullets", ())),
    )


def load(path: Path) -> Document:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return Document(
        doc_id=raw["doc_id"],
        title=raw["title"],
        type=raw["type"],
        format=raw["format"],
        version=str(raw["version"]),
        effective_date=raw["effective_date"],
        status=raw["status"],
        owner_dept=raw["owner_dept"],
        access_level=raw["access_level"],
        sections=tuple(_section(s) for s in raw["sections"]),
    )


def load_all(content_dir: Path = CONTENT_DIR) -> list[Document]:
    return [load(p) for p in sorted(content_dir.glob("RD-*.yaml"))]
