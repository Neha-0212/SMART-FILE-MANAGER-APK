"""Backend API tests for Hybrid Semantic Search (GREP/CORPUS).

Covers:
- /api/health, /api/stats
- /api/documents CRUD (upload txt + unsupported/empty rejection)
- Ingestion lifecycle (queued -> ready)
- /api/search: empty query (400), empty index, hybrid scores, synthesize with Groq
- Hybrid ranking correctness with two distinct docs
"""
from __future__ import annotations

import io
import os
import time
from pathlib import Path

import pytest
import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") if os.environ.get("REACT_APP_BACKEND_URL") else None
if not BASE_URL:
    # fallback to frontend/.env
    fe_env = Path("/app/frontend/.env")
    if fe_env.exists():
        for line in fe_env.read_text().splitlines():
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip().rstrip("/")
                break
assert BASE_URL, "REACT_APP_BACKEND_URL must be set"

API = f"{BASE_URL}/api"
TIMEOUT_NORMAL = 30
TIMEOUT_SEARCH = 180  # first search can take long on cold start


@pytest.fixture(scope="session")
def session():
    s = requests.Session()
    yield s


@pytest.fixture(scope="session", autouse=True)
def cleanup_before(session):
    """Delete any existing TEST_ prefixed docs to start clean."""
    try:
        r = session.get(f"{API}/documents", timeout=TIMEOUT_NORMAL)
        if r.status_code == 200:
            for d in r.json():
                if d.get("filename", "").startswith("TEST_"):
                    session.delete(f"{API}/documents/{d['id']}", timeout=TIMEOUT_NORMAL)
    except Exception as e:
        print(f"Cleanup warning: {e}")
    yield
    # teardown
    try:
        r = session.get(f"{API}/documents", timeout=TIMEOUT_NORMAL)
        if r.status_code == 200:
            for d in r.json():
                if d.get("filename", "").startswith("TEST_"):
                    session.delete(f"{API}/documents/{d['id']}", timeout=TIMEOUT_NORMAL)
    except Exception:
        pass


def _wait_ready(session, doc_id: str, timeout: int = 120) -> dict:
    start = time.time()
    last = None
    while time.time() - start < timeout:
        r = session.get(f"{API}/documents", timeout=TIMEOUT_NORMAL)
        assert r.status_code == 200
        for d in r.json():
            if d["id"] == doc_id:
                last = d
                if d["status"] in ("ready", "error"):
                    return d
        time.sleep(1.0)
    return last or {}


# ---------- Health & Stats ----------
class TestHealthAndStats:
    def test_health(self, session):
        r = session.get(f"{API}/health", timeout=TIMEOUT_NORMAL)
        assert r.status_code == 200
        assert r.json() == {"ok": True}

    def test_stats_shape(self, session):
        r = session.get(f"{API}/stats", timeout=TIMEOUT_NORMAL)
        assert r.status_code == 200
        d = r.json()
        for k in ("num_documents", "num_chunks", "embed_dim", "embed_model", "rerank_model", "ready"):
            assert k in d, f"Missing key {k}"
        assert isinstance(d["num_documents"], int)
        assert isinstance(d["num_chunks"], int)
        assert "MiniLM" in d["embed_model"]
        assert "cross-encoder" in d["rerank_model"] or "ms-marco" in d["rerank_model"]


# ---------- Document Upload ----------
class TestDocumentUpload:
    def test_upload_unsupported_type(self, session):
        files = {"file": ("TEST_bad.xyz", b"hello", "application/octet-stream")}
        r = session.post(f"{API}/documents", files=files, timeout=TIMEOUT_NORMAL)
        assert r.status_code == 400
        assert "Unsupported" in r.json().get("detail", "")

    def test_upload_empty_file(self, session):
        files = {"file": ("TEST_empty.txt", b"", "text/plain")}
        r = session.post(f"{API}/documents", files=files, timeout=TIMEOUT_NORMAL)
        assert r.status_code == 400
        assert "Empty" in r.json().get("detail", "")

    def test_upload_txt_ingest_lifecycle(self, session):
        content = (
            "TEST_alpha. This document discusses cooking pasta. "
            "Boil water with salt. Add spaghetti and cook al dente. "
            "Drain the pasta and serve with marinara sauce. Italian cuisine basics."
        ).encode("utf-8")
        files = {"file": ("TEST_pasta.txt", content, "text/plain")}
        r = session.post(f"{API}/documents", files=files, timeout=TIMEOUT_NORMAL)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["status"] in ("queued", "extracting", "chunking", "embedding", "ready")
        assert d["size_bytes"] == len(content)
        doc_id = d["id"]

        final = _wait_ready(session, doc_id, timeout=180)
        assert final.get("status") == "ready", f"Expected ready, got {final}"
        assert final["num_chunks"] > 0

    def test_list_documents(self, session):
        r = session.get(f"{API}/documents", timeout=TIMEOUT_NORMAL)
        assert r.status_code == 200
        docs = r.json()
        assert isinstance(docs, list)
        # At least our pasta doc
        assert any(d["filename"] == "TEST_pasta.txt" for d in docs)


# ---------- Search ----------
class TestSearch:
    def test_search_empty_query_400(self, session):
        r = session.post(f"{API}/search", json={"query": "", "top_k": 5}, timeout=TIMEOUT_NORMAL)
        assert r.status_code == 400

    def test_search_with_pasta_doc(self, session):
        # Warm search (models may be cold on first call)
        r = session.post(
            f"{API}/search",
            json={"query": "how to cook pasta", "top_k": 5, "synthesize": False},
            timeout=TIMEOUT_SEARCH,
        )
        assert r.status_code == 200, r.text
        data = r.json()
        for k in ("query", "passages", "retrieval_ms", "rerank_ms", "total_chunks"):
            assert k in data
        assert len(data["passages"]) >= 1
        p = data["passages"][0]
        for k in ("bm25_score", "vector_score", "rerank_score", "final_score", "filename", "text"):
            assert k in p
        assert isinstance(p["final_score"], (int, float))


# ---------- Hybrid Ranking Correctness ----------
class TestHybridRanking:
    @pytest.fixture(scope="class")
    def two_docs(self):
        s = requests.Session()
        # Upload neural networks doc
        nn = (
            "TEST_beta. Training neural networks requires gradient descent. "
            "Backpropagation computes derivatives of the loss function with respect "
            "to model weights. Common optimizers include Adam and SGD. "
            "Batch normalization stabilizes training deep learning models."
        ).encode("utf-8")
        r = s.post(f"{API}/documents", files={"file": ("TEST_nn.txt", nn, "text/plain")}, timeout=TIMEOUT_NORMAL)
        assert r.status_code == 200
        nn_id = r.json()["id"]
        _wait_ready(s, nn_id, timeout=180)

        yield {"nn_id": nn_id}

        s.delete(f"{API}/documents/{nn_id}", timeout=TIMEOUT_NORMAL)

    def test_top_passage_matches_topic(self, session, two_docs):
        r = session.post(
            f"{API}/search",
            json={"query": "gradient descent backpropagation", "top_k": 5, "synthesize": False},
            timeout=TIMEOUT_SEARCH,
        )
        assert r.status_code == 200
        passages = r.json()["passages"]
        assert len(passages) >= 1
        assert passages[0]["filename"] == "TEST_nn.txt", f"Top passage not from NN doc: {passages[0]['filename']}"

    def test_top_passage_matches_pasta_topic(self, session, two_docs):
        r = session.post(
            f"{API}/search",
            json={"query": "boil spaghetti marinara sauce", "top_k": 5, "synthesize": False},
            timeout=TIMEOUT_SEARCH,
        )
        assert r.status_code == 200
        passages = r.json()["passages"]
        assert len(passages) >= 1
        assert passages[0]["filename"] == "TEST_pasta.txt"


# ---------- Synthesize (Groq) ----------
class TestSynthesize:
    def test_synthesize_produces_answer(self, session):
        r = session.post(
            f"{API}/search",
            json={"query": "how do I cook pasta?", "top_k": 5, "synthesize": True},
            timeout=TIMEOUT_SEARCH,
        )
        assert r.status_code == 200
        data = r.json()
        assert data["passages"], "No passages returned"
        assert data.get("answer"), f"No answer synthesized: {data}"
        assert isinstance(data["answer"], str) and len(data["answer"]) > 5
        assert data.get("answer_latency_ms") is not None


# ---------- Delete ----------
class TestDelete:
    def test_delete_and_verify_404(self, session):
        # create a throwaway
        files = {"file": ("TEST_del.txt", b"simple delete test content", "text/plain")}
        r = session.post(f"{API}/documents", files=files, timeout=TIMEOUT_NORMAL)
        assert r.status_code == 200
        did = r.json()["id"]
        _wait_ready(session, did, timeout=120)

        r = session.delete(f"{API}/documents/{did}", timeout=TIMEOUT_NORMAL)
        assert r.status_code == 200
        # GET list should not contain it
        r = session.get(f"{API}/documents", timeout=TIMEOUT_NORMAL)
        ids = [d["id"] for d in r.json()]
        assert did not in ids

        # Delete again → 404
        r = session.delete(f"{API}/documents/{did}", timeout=TIMEOUT_NORMAL)
        assert r.status_code == 404


# ---------- Empty index search ----------
class TestEmptyIndexSearch:
    """Only runs if index is empty. We skip otherwise to avoid destructive deletion."""

    def test_search_empty_index_returns_empty_passages(self, session):
        r = session.get(f"{API}/stats", timeout=TIMEOUT_NORMAL)
        if r.json()["num_chunks"] > 0:
            pytest.skip("Index not empty, skipping empty-index behavior test")
        r = session.post(f"{API}/search", json={"query": "anything", "top_k": 5}, timeout=TIMEOUT_NORMAL)
        assert r.status_code == 200
        assert r.json()["passages"] == []
