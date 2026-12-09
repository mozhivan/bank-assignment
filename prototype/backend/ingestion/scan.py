"""Stage 5: screen every passage for prompt injection and personal data, detect-only (FR-082).
A flagged passage is stored but quarantined, with the reason, and is never retrieved."""

from __future__ import annotations

from dataclasses import dataclass

from app.guardrails.injection import InjectionScreen
from app.guardrails.pii import detect_pii
from ingestion.chunk import Chunk

_SCREEN = InjectionScreen()


@dataclass(frozen=True)
class ScannedChunk:
    chunk: Chunk
    quarantine_reason: str | None


def scan(chunks: list[Chunk]) -> list[ScannedChunk]:
    scanned = []
    for chunk in chunks:
        reasons = [f"prompt injection ({f.pattern})" for f in _SCREEN.scan(chunk.text)]
        kinds = sorted({m.kind for m in detect_pii(chunk.text)})
        if kinds:
            reasons.append(f"personal data ({', '.join(kinds)})")
        scanned.append(ScannedChunk(chunk, "; ".join(reasons) or None))
    return scanned
