"""Helpers for the tests that hold the scripted Q&A answers (spec §8) against the Reference
Documents at each stage: content (T-020), rendering (T-021), ingestion (T-022), retrieval (T-023)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import yaml

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "app" / "llm" / "scripts" / "qa"


def load_scripts() -> dict[str, dict]:
    """PQ-01 … PQ-14 by ID."""
    scripts = (yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(SCRIPTS_DIR.glob("PQ-*.yaml")))
    return {s["id"]: s for s in scripts}


def citations() -> Iterator[tuple[str, str, dict]]:
    """(question ID, role, cite) for every scripted sentence."""
    for pq, script in load_scripts().items():
        for role, sentences in script.get("answers", {}).items():
            for sentence in sentences:
                yield pq, role, sentence["cite"]


def plain(text: str) -> str:
    """Whitespace collapsed, so text compares across line wrapping and paragraph breaks."""
    return " ".join(text.split())
