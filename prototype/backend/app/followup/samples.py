"""The three sample Meeting Notes (spec §9, FR-032): `llm/scripts/followup/MN-x.yaml`. Notes match
a sample when their normalised text (lower case, whitespace collapsed) has the same SHA-256; any
other edit, however small, sends them to the heuristic extractor."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import yaml

SAMPLES_DIR = Path(__file__).resolve().parents[1] / "llm" / "scripts" / "followup"


@dataclass(frozen=True)
class Sample:
    id: str
    title: str
    profile: str
    notes: str
    notes_sha256: str
    extraction: dict[str, Any]


def normalise_notes(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def notes_sha256(text: str) -> str:
    return hashlib.sha256(normalise_notes(text).encode("utf-8")).hexdigest()


@cache
def load_samples(directory: Path = SAMPLES_DIR) -> dict[str, Sample]:
    samples = {}
    for path in sorted(directory.glob("MN-*.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        samples[raw["id"]] = Sample(
            id=raw["id"], title=raw["title"], profile=raw["profile"], notes=raw["notes"],
            notes_sha256=raw["notes_sha256"], extraction=raw["extraction"],
        )
    return samples


def sample_for_hash(digest: str) -> Sample | None:
    return next((s for s in load_samples().values() if s.notes_sha256 == digest), None)


def match_sample(notes: str) -> str | None:
    sample = sample_for_hash(notes_sha256(notes))
    return sample.id if sample else None
