"""Local embeddings with fastembed (plan §2): the multilingual MiniLM baked into the image at
/models, so nothing is downloaded at run time (NFR-001). Shared by ingestion and retrieval."""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache

BATCH_SIZE = 32  # plan §5.10, stage 6


@lru_cache
def _model(name: str):
    from fastembed import TextEmbedding  # imported lazily: loading it takes a moment

    return TextEmbedding(model_name=name)


def embed(texts: Sequence[str], model_name: str) -> list[list[float]]:
    if not texts:
        return []
    return [vector.tolist() for vector in _model(model_name).embed(list(texts), batch_size=BATCH_SIZE)]
