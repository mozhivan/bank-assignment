"""Stage 1: find the Reference Document files and fingerprint them by content (FR-080, FR-081)."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

SUPPORTED = {".pdf": "pdf", ".docx": "docx", ".md": "md"}


@dataclass(frozen=True)
class SourceFile:
    path: Path
    format: str
    sha256: str

    @property
    def name(self) -> str:
        return self.path.name


def discover(source_dir: Path) -> list[SourceFile]:
    files = []
    for path in sorted(source_dir.iterdir()):
        if path.is_file() and path.suffix.lower() in SUPPORTED and path.name.lower() != "readme.md":
            files.append(SourceFile(path, SUPPORTED[path.suffix.lower()], hashlib.sha256(path.read_bytes()).hexdigest()))
    return files
