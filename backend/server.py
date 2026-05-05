"""FastAPI server for hybrid semantic search (BM25 + vector + rerank)."""
from __future__ import annotations

import asyncio
import logging
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).parent / ".env")

from ingest import extract_text, chunk_text
from models_nlp import embed_dim, embed_query, embed_texts, rerank
from hybrid_index import index as hybrid_index

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
log = logging.getLogger("rag")

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
STORAGE_DIR = Path(os.environ.get("STORAGE_DIR", "/app/storage"))
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]
documents = db["documents"]
chunks = db["chunks"]

app = FastAPI(title="Hybrid Semantic Search")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Models ----------
class DocumentOut(BaseModel):
    id: str
    filename: str
    size_bytes: int
    num_chunks: int
    status: str
    created_at: str
    error: str | None = None


class ChunkOut(BaseModel):
    id: str
    document_id: str
    filename: str
    page: int
    text: str
    bm25_score: float
    vector_score: float
    rerank_score: float
    final_score: float
    highlights: list[str] = Field(default_factory=list)


class SearchIn(BaseModel):
    query: str
    top_k: int = 8
    synthesize: bool = False


class SearchOut(BaseModel):
    query: str
    passages: list[ChunkOut]
    answer: str | None = None
    answer_latency_ms: int | None = None
    retrieval_ms: int
    rerank_ms: int
    total_chunks: int


class StatsOut(BaseModel):
    num_documents: int
    num_chunks: int
    embed_dim: int
    embed_model: str
    rerank_model: str
    ready: bool


# ---------- Helpers ----------
async def rebuild_index() -> None:
    cursor = chunks.find(
        {},
        {"_id": 1, "document_id": 1, "filename": 1, "page": 1, "text": 1, "embedding": 1},
    )
    data = await cursor.to_list(length=None)
    if not data:
        hybrid_index.rebuild([])
        return
    await asyncio.to_thread(hybrid_index.rebuild, data)
    log.info("Index rebuilt: %d chunks", hybrid_index.size())


async def ingest_document(doc_id: str, filename: str, data: bytes) -> None:
    try:
        await documents.update_one({"_id": doc_id}, {"$set": {"status": "extracting"}})
        text = await asyncio.to_thread(extract_text, filename, data)
        if not text.strip():
            raise ValueError("No extractable text found in document")

        await documents.update_one({"_id": doc_id}, {"$set": {"status": "chunking"}})
        chunk_dicts = await asyncio.to_thread(chunk_text, text)
        if not chunk_dicts:
            raise ValueError("Document produced zero chunks")

        await documents.update_one({"_id": doc_id}, {"$set": {"status": "embedding"}})
        texts = [c["text"] for c in chunk_dicts]
        embeddings = await asyncio.to_thread(embed_texts, texts)

        rows = []
        for i, (c, emb) in enumerate(zip(chunk_dicts, embeddings)):
            rows.append(
                {
                    "_id": str(uuid.uuid4()),
                    "document_id": doc_id,
                    "filename": filename,
                    "chunk_index": i,
                    "page": c.get("page", 1),
                    "text": c["text"],
                    "embedding": emb,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            )
        if rows:
            await chunks.insert_many(rows)

        await documents.update_one(
            {"_id": doc_id},
            {"$set": {"status": "ready", "num_chunks": len(rows), "error": None}},
        )
        await rebuild_index()
    except Exception as e:
        log.exception("Ingest failed for %s", filename)
        await documents.update_one(
            {"_id": doc_id}, {"$set": {"status": "error", "error": str(e)}}
        )


_STOPWORDS = {
    "the", "and", "for", "are", "but", "not", "you", "all", "any", "can",
    "her", "his", "she", "him", "was", "one", "our", "out", "day", "get",
    "has", "had", "how", "let", "put", "say", "see", "two", "way", "who",
    "will", "with", "this", "that", "from", "what", "when", "where", "which",
    "why", "who", "does", "did", "do", "is", "it", "its", "be", "been",
    "being", "have", "having", "about", "into", "than", "then", "them",
    "they", "their", "there", "these", "those", "your", "just", "like",
    "some", "over", "very", "work", "also",
}


def _highlights(query: str, text: str, max_terms: int = 6) -> list[str]:
    terms = re.findall(r"[A-Za-z0-9]{3,}", query.lower())
    seen: list[str] = []
    for t in terms:
        if t in _STOPWORDS:
            continue
        if t not in seen:
            seen.append(t)
        if len(seen) >= max_terms:
            break
    return seen


def _doc_to_out(d: dict) -> DocumentOut:
    return DocumentOut(
        id=str(d["_id"]),
        filename=d["filename"],
        size_bytes=d.get("size_bytes", 0),
        num_chunks=d.get("num_chunks", 0),
        status=d.get("status", "pending"),
        created_at=d.get("created_at", ""),
        error=d.get("error"),
    )


async def groq_answer(query: str, passages: list[dict]) -> tuple[str, int]:
    if not GROQ_API_KEY:
        return "", 0
    context = "\n\n".join(
        f"[Source {i + 1} | {p['filename']} · p{p['page']}]\n{p['text']}"
        for i, p in enumerate(passages[:6])
    )
    prompt = (
        "You are a precise research assistant. Answer the user's question using ONLY "
        "the numbered sources below. Cite sources inline like [1], [2]. If the answer "
        "is not in the sources, reply: \"I cannot find that in the provided documents.\"\n\n"
        f"SOURCES:\n{context}\n\nQUESTION: {query}\n\nANSWER:"
    )
    body = {
        "model": GROQ_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
        "max_tokens": 700,
    }
    t0 = time.time()
    try:
        async with httpx.AsyncClient(timeout=45.0) as http:
            r = await http.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                json=body,
            )
            r.raise_for_status()
            data = r.json()
            content = data["choices"][0]["message"]["content"].strip()
            return content, int((time.time() - t0) * 1000)
    except Exception as e:
        log.warning("Groq answer failed: %s", e)
        return "", int((time.time() - t0) * 1000)


# ---------- Routes ----------
@app.get("/api/health")
async def health():
    return {"ok": True}


@app.get("/api/stats", response_model=StatsOut)
async def stats():
    num_docs = await documents.count_documents({})
    num_chunks = await chunks.count_documents({})
    return StatsOut(
        num_documents=num_docs,
        num_chunks=num_chunks,
        embed_dim=embed_dim() if hybrid_index.size() else 384,
        embed_model=os.environ.get("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
        rerank_model=os.environ.get("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"),
        ready=hybrid_index.size() > 0,
    )


@app.get("/api/documents", response_model=list[DocumentOut])
async def list_documents():
    cursor = documents.find({}, {"embedding": 0}).sort("created_at", -1)
    items = await cursor.to_list(length=500)
    return [_doc_to_out(d) for d in items]


@app.post("/api/documents", response_model=DocumentOut)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")
    allowed = (".pdf", ".docx", ".txt", ".md")
    if not file.filename.lower().endswith(allowed):
        raise HTTPException(status_code=400, detail=f"Unsupported type. Allowed: {allowed}")
    data = await file.read()
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(data) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large (max 25MB)")

    doc_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    doc = {
        "_id": doc_id,
        "filename": file.filename,
        "size_bytes": len(data),
        "num_chunks": 0,
        "status": "queued",
        "created_at": now,
        "error": None,
    }
    await documents.insert_one(doc)
    asyncio.create_task(ingest_document(doc_id, file.filename, data))
    return _doc_to_out(doc)


@app.delete("/api/documents/{doc_id}")
async def delete_document(doc_id: str):
    res = await documents.delete_one({"_id": doc_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Document not found")
    await chunks.delete_many({"document_id": doc_id})
    await rebuild_index()
    return {"ok": True}


@app.post("/api/search", response_model=SearchOut)
async def search(body: SearchIn):
    q = (body.query or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="Empty query")
    if hybrid_index.size() == 0:
        return SearchOut(
            query=q,
            passages=[],
            answer=None,
            retrieval_ms=0,
            rerank_ms=0,
            total_chunks=0,
        )

    t0 = time.time()
    qv = await asyncio.to_thread(embed_query, q)
    prelim = await asyncio.to_thread(
        hybrid_index.search, q, qv, 30, 30, max(body.top_k, 10)
    )
    retrieval_ms = int((time.time() - t0) * 1000)

    t1 = time.time()
    if prelim:
        rer_scores = await asyncio.to_thread(rerank, q, [r["doc"]["text"] for r in prelim])
        for r, s in zip(prelim, rer_scores):
            r["rerank_score"] = float(s)
        # Final score: weighted combination — rerank dominates, with BM25/vector for tiebreak
        if len(prelim) == 1:
            prelim[0]["final_score"] = 1.0
        else:
            mx = max(r["rerank_score"] for r in prelim)
            mn = min(r["rerank_score"] for r in prelim)
            span = mx - mn if mx - mn > 1e-9 else 1.0
            for r in prelim:
                rn = (r["rerank_score"] - mn) / span
                r["final_score"] = 0.7 * rn + 0.15 * r["bm25_norm"] + 0.15 * r["vector_norm"]
        prelim.sort(key=lambda r: r["final_score"], reverse=True)
    rerank_ms = int((time.time() - t1) * 1000)

    top = prelim[: body.top_k]
    highlights = _highlights(q, "")

    passages = [
        ChunkOut(
            id=r["chunk_id"],
            document_id=r["doc"]["document_id"],
            filename=r["doc"]["filename"],
            page=int(r["doc"].get("page", 1)),
            text=r["doc"]["text"],
            bm25_score=round(r["bm25_score"], 4),
            vector_score=round(r["vector_score"], 4),
            rerank_score=round(r.get("rerank_score", 0.0), 4),
            final_score=round(r.get("final_score", 0.0), 4),
            highlights=highlights,
        )
        for r in top
    ]

    answer: str | None = None
    answer_ms: int | None = None
    if body.synthesize and passages:
        ans, ams = await groq_answer(q, [r["doc"] for r in top])
        answer = ans or None
        answer_ms = ams

    return SearchOut(
        query=q,
        passages=passages,
        answer=answer,
        answer_latency_ms=answer_ms,
        retrieval_ms=retrieval_ms,
        rerank_ms=rerank_ms,
        total_chunks=hybrid_index.size(),
    )


# ---------- Startup ----------
@app.on_event("startup")
async def on_startup():
    await documents.create_index("created_at")
    await chunks.create_index("document_id")
    await rebuild_index()
    log.info("Startup complete. Index size=%d", hybrid_index.size())
