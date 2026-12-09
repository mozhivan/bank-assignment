"""Stage 4 (and part of 2): the FR-073 metadata of a document, read from the header block every
generated file carries, with the filename as a fallback (plan §5.10)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

# The header block's labels, in order (docgen/model.py METADATA_LABELS).
LABELS = ("Document ID", "Title", "Type", "Version", "Effective date", "Status", "Owner department", "Access level")
_KEYS = ("doc_id", "title", "type", "version", "effective_date", "status", "owner_dept", "access_level")
_HEADER = re.compile(
    r"\s+".join(f"{re.escape(label)}\\s+(?P<{key}>.+?)" for label, key in zip(LABELS, _KEYS, strict=True))
    + r"(?:\s|$)",
    re.DOTALL,
)
_FILENAME = re.compile(r"^(?P<doc_id>RD-\d+)_(?P<slug>[a-z0-9-]+)_v(?P<version>[\w.]+)\.\w+$")


class MetadataError(ValueError):
    pass


@dataclass(frozen=True)
class DocMeta:
    doc_id: str
    title: str
    type: str
    version: str
    effective_date: date
    status: str  # effective | superseded
    owner_dept: str
    access_level: str  # standard | restricted

    @staticmethod
    def parse_version(version: str) -> tuple[int, ...]:
        """'2.0' -> (2, 0), so versions compare as numbers ('10.0' after '9.0')."""
        return tuple(int(part) for part in re.findall(r"\d+", version)) or (0,)


def _normalise(fields: dict[str, str]) -> DocMeta:
    status = fields["status"].strip().lower()
    access = fields["access_level"].strip().lower()
    if status not in ("effective", "superseded"):
        raise MetadataError(f"unknown status {fields['status']!r}")
    if access not in ("standard", "restricted"):
        raise MetadataError(f"unknown access level {fields['access_level']!r}")
    return DocMeta(
        doc_id=fields["doc_id"].strip(),
        title=fields["title"].strip(),
        type=fields["type"].strip(),
        version=str(fields["version"]).strip(),
        effective_date=date.fromisoformat(str(fields["effective_date"]).strip()),
        status=status,
        owner_dept=fields["owner_dept"].strip(),
        access_level=access,
    )


def from_header_text(text: str) -> DocMeta | None:
    """The key/value table of a PDF or DOCX, as extracted text ('Document ID RD-02 Title ...')."""
    # Table cells may arrive as 'Document ID | RD-06' (DOCX) or 'Document ID RD-02' (PDF).
    match = _HEADER.search(re.sub(r"\s+", " ", re.sub(r"\s*\|\s*", " ", text)))
    if not match:
        return None
    fields = match.groupdict()
    fields["access_level"] = fields["access_level"].split()[0]
    return _normalise(fields)


def from_mapping(values: dict) -> DocMeta | None:
    """The YAML front matter of a Markdown file."""
    if not all(values.get(key) not in (None, "") for key in _KEYS):
        return None
    return _normalise({key: str(values[key]) for key in _KEYS})


def from_filename(name: str) -> DocMeta:
    """Fallback when a file has no header block: ID, title and version from the name. Access is
    Restricted, so a file of unknown standing is never shown to an RM by mistake."""
    match = _FILENAME.match(name)
    if not match:
        raise MetadataError(f"no metadata header and the filename {name!r} doesn't follow RD-xx_title_vN")
    return DocMeta(
        doc_id=match["doc_id"],
        title=match["slug"].replace("-", " ").capitalize(),
        type="Unknown",
        version=match["version"],
        effective_date=date(1970, 1, 1),
        status="effective",
        owner_dept="Unknown",
        access_level="restricted",
    )
