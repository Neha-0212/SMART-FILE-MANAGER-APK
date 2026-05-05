"""Hybrid retrieval index: BM25 + dense vectors + cross-encoder reranking.

All state lives in Mongo; this module maintains an in-process index rebuilt on
change. Suitable for moderate document counts (thousands of chunks).
"""
from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field

import numpy as np
from rank_bm25 import BM25Okapi

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text or "")]


@dataclass
class IndexState:
    ids: list[str] = field(default_factory=list)
    docs: list[dict] = field(default_factory=list)  # chunk docs from Mongo
    bm25: BM25Okapi | None = None
    vectors: np.ndarray | None = None  # shape (N, D), L2-normalized


class HybridIndex:
    """In-memory hybrid index rebuilt from Mongo chunks."""

    def __init__(self) -> None:
        self.state = IndexState()
        self._lock = threading.Lock()

    def size(self) -> int:
        return len(self.state.ids)

    def rebuild(self, chunks: list[dict]) -> None:
        """chunks: list of dicts with _id, text, embedding (list[float])."""
        with self._lock:
            if not chunks:
                self.state = IndexState()
                return
            ids = [str(c["_id"]) for c in chunks]
            texts_tokens = [tokenize(c["text"]) for c in chunks]
            bm25 = BM25Okapi(texts_tokens) if texts_tokens else None
            vecs = np.asarray([c["embedding"] for c in chunks], dtype=np.float32)
            # Normalize
            norms = np.linalg.norm(vecs, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            vecs = vecs / norms
            self.state = IndexState(ids=ids, docs=chunks, bm25=bm25, vectors=vecs)

    def search(
        self,
        query: str,
        query_embedding: list[float],
        k_bm25: int = 25,
        k_vec: int = 25,
        top_k: int = 10,
    ) -> list[dict]:
        with self._lock:
            state = self.state
        if not state.ids:
            return []

        # BM25
        q_tokens = tokenize(query)
        bm25_scores = (
            state.bm25.get_scores(q_tokens) if state.bm25 and q_tokens else np.zeros(len(state.ids))
        )
        bm25_scores = np.asarray(bm25_scores, dtype=np.float32)

        # Vector
        qv = np.asarray(query_embedding, dtype=np.float32)
        n = np.linalg.norm(qv)
        if n > 0:
            qv = qv / n
        vec_scores = state.vectors @ qv if state.vectors is not None else np.zeros(len(state.ids))

        # Normalize to 0..1 per method for fusion-visibility
        def _norm(arr: np.ndarray) -> np.ndarray:
            if arr.size == 0:
                return arr
            lo, hi = float(arr.min()), float(arr.max())
            if hi - lo < 1e-9:
                return np.zeros_like(arr)
            return (arr - lo) / (hi - lo)

        bm25_n = _norm(bm25_scores)
        vec_n = _norm(vec_scores)

        # Take union of top candidates
        top_bm25 = set(np.argsort(-bm25_scores)[:k_bm25].tolist())
        top_vec = set(np.argsort(-vec_scores)[:k_vec].tolist())
        candidates = sorted(top_bm25 | top_vec)

        # Preliminary fusion score (used only to limit rerank candidates)
        results = []
        for i in candidates:
            fused = 0.5 * float(bm25_n[i]) + 0.5 * float(vec_n[i])
            results.append(
                {
                    "idx": i,
                    "chunk_id": state.ids[i],
                    "doc": state.docs[i],
                    "bm25_score": float(bm25_scores[i]),
                    "bm25_norm": float(bm25_n[i]),
                    "vector_score": float(vec_scores[i]),
                    "vector_norm": float(vec_n[i]),
                    "fused_score": fused,
                }
            )
        # Limit to top candidates by fused score before rerank
        results.sort(key=lambda r: r["fused_score"], reverse=True)
        return results[: max(top_k * 3, top_k)]


index = HybridIndex()
