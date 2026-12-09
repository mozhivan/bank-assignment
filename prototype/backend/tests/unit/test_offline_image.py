"""NFR-001: after the build, nothing is fetched at runtime. The embedding model is baked into the
image and the Hugging Face hub is switched off, so retrieval works with no network."""

from __future__ import annotations

import os
from pathlib import Path

from app.config import get_settings
from app.retrieval.embedder import embed


def test_NFR_001_the_embedding_model_is_in_the_image_and_used_offline():
    assert os.environ.get("HF_HUB_OFFLINE") == "1"
    cache = Path(os.environ["FASTEMBED_CACHE_PATH"])
    assert any(cache.rglob("*.onnx")), "the model's weights are in the image"

    [vector] = embed(["What is the maximum unsecured overdraft limit?"], get_settings().embedding_model)
    assert len(vector) > 0
