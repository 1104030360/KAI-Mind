"""
Vector Utilities
================

Lightweight helpers to encode文本為向量並計算相似度。這個模組透過
``sentence_transformers``（或 tests/conftest.py 提供的 stub）運作，因此即使在
CI 環境也能保持 determinism。
"""

from __future__ import annotations

from typing import Iterable, List, Sequence

import numpy as np

try:
    from sentence_transformers import SentenceTransformer, util
except Exception:  # pragma: no cover - 被 tests 中的 stub 取代
    SentenceTransformer = None  # type: ignore
    util = None  # type: ignore

_encoder_cache = {}


def _get_encoder(model_name: str = "all-MiniLM-L6-v2"):
    """Return a cached ``SentenceTransformer`` instance (or stub)."""
    if model_name not in _encoder_cache:
        if SentenceTransformer is None:  # pragma: no cover
            raise RuntimeError("sentence_transformers not available")
        _encoder_cache[model_name] = SentenceTransformer(model_name)
    return _encoder_cache[model_name]


def text_to_embedding(text: str, *, encoder=None) -> np.ndarray:
    """Encode單一字串並回傳 1D 向量。"""
    enc = encoder or _get_encoder()
    vector = enc.encode([text])[0]
    return np.asarray(vector, dtype=np.float32)


def batch_encode(
    texts: Sequence[str],
    *,
    batch_size: int = 32,
    encoder=None,
) -> List[np.ndarray]:
    """Encode一批文本（維持順序）。"""
    enc = encoder or _get_encoder()
    results: List[np.ndarray] = []
    for start in range(0, len(texts), max(batch_size, 1)):
        batch = texts[start : start + batch_size]
        vectors = enc.encode(batch)
        for vec in vectors:
            results.append(np.asarray(vec, dtype=np.float32))
    return results


def cosine_similarity(vec_a: Iterable[float], vec_b: Iterable[float]) -> float:
    """Compute cosine similarity between兩個向量。"""
    a = np.asarray(list(vec_a), dtype=np.float32)
    b = np.asarray(list(vec_b), dtype=np.float32)
    if np.linalg.norm(a) == 0 or np.linalg.norm(b) == 0:
        return 0.0
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


__all__ = ["text_to_embedding", "batch_encode", "cosine_similarity"]
