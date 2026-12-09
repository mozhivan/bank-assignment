"""Stage 6: embed every passage locally, in batches of 32 (plan §5.10)."""

from __future__ import annotations

from app.retrieval.embedder import embed
from ingestion.metadata import DocMeta
from ingestion.scan import ScannedChunk


def passage_input(meta: DocMeta, section_path: str, text: str) -> str:
    """What gets embedded: the title and heading give a short passage its context."""
    return f"{meta.title}. {section_path}.\n{text}"


def embed_chunks(meta: DocMeta, chunks: list[ScannedChunk], model_name: str) -> list[list[float]]:
    return embed([passage_input(meta, c.chunk.section_path, c.chunk.text) for c in chunks], model_name)
