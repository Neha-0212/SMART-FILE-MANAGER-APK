"""Embedding & cross-encoder reranker wrappers (lazy-loaded, thread-safe).

Lazy loading avoids paying the model download cost on process start. Uses a
module-level cache dict instead of `global` declarations so static analysers
don't flag the re-assignment pattern as a potential undefined-variable bug.
"""
from __future__ import annotations

import os
import threading

import numpy as np


EMBED_MODEL = os.environ.get("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
RERANK_MODEL = os.environ.get("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")

_locks = {"embed": threading.Lock(), "rerank": threading.Lock()}
_cache: dict[str, object] = {"embed": None, "rerank": None}


def get_embed_model():
    cached = _cache["embed"]
    if cached is not None:
        return cached
    with _locks["embed"]:
        if _cache["embed"] is None:
            from sentence_transformers import SentenceTransformer
            _cache["embed"] = SentenceTransformer(EMBED_MODEL, device="cpu")
    return _cache["embed"]


def get_rerank_model():
    cached = _cache["rerank"]
    if cached is not None:
        return cached
    with _locks["rerank"]:
        if _cache["rerank"] is None:
            from sentence_transformers import CrossEncoder
            _cache["rerank"] = CrossEncoder(RERANK_MODEL, device="cpu")
    return _cache["rerank"]


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    model = get_embed_model()
    vecs = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=False,
    )
    return vecs.astype(np.float32).tolist()


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]


def rerank(query: str, passages: list[str]) -> list[float]:
    if not passages:
        return []
    model = get_rerank_model()
    pairs = [(query, p) for p in passages]
    scores = model.predict(pairs, batch_size=16, show_progress_bar=False)
    return [float(s) for s in scores]


def embed_dim() -> int:
    return int(get_embed_model().get_sentence_embedding_dimension())
