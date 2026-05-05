# GREP/CORPUS — Hybrid Semantic Search

## Original problem statement
Built a full-stack AI-powered semantic search system with a React SPA and FastAPI backend, implementing hybrid retrieval (BM25 + vector search) with cross-encoder reranking for accurate multi-document question answering.

## User choices (gathered 2026-05-02)
- Document ingestion: **Upload PDF / DOCX / TXT** (drag-and-drop, max 25MB/file).
- Answer generation: retrieve passages by default; **optional Groq synthesis** (`llama-3.3-70b-versatile`) toggle in UI.
- Retrieval stack: **rank_bm25 + sentence-transformers (all-MiniLM-L6-v2, 384d) + cross-encoder (ms-marco-MiniLM-L-6-v2)**; everything local/CPU.
- Storage: **MongoDB** (collections: `documents`, `chunks`).
- Auth: **none** (single-user tool).

## Architecture
- **Backend** (`/app/backend`):
  - `server.py` — FastAPI app + routes (`/api/health`, `/api/stats`, `/api/documents` [GET/POST/DELETE], `/api/search`) + Groq integration.
  - `ingest.py` — PDF/DOCX/TXT extraction + word-window chunking (900 tokens / 150 overlap) with per-chunk page tracking.
  - `models_nlp.py` — lazy-loaded embedding + cross-encoder wrappers (CPU only).
  - `hybrid_index.py` — in-process `HybridIndex` (BM25Okapi + normalized dense vectors). Rebuilt from Mongo on startup, upload, and delete.
- **Frontend** (`/app/frontend/src`):
  - `App.js` — 12-col control-room grid; stats + docs (sidebar) / search + results (main).
  - `components/SearchBar.jsx` — massive border-bottom command-line input + synthesize toggle + ASCII progress.
  - `components/DocumentPanel.jsx` — dropzone, ingestion queue with status progression, library list.
  - `components/PassageCard.jsx` — per-passage card with BM25 / Vector / Rerank score grid.
  - `components/AnswerCard.jsx` — hero synthesized-answer card with brutalist offset shadow.
  - `components/StatsPanel.jsx` — system metadata (docs / chunks / dim / state).
- **Design**: Swiss high-contrast neo-brutalism, light theme, Outfit / IBM Plex Sans / JetBrains Mono, accent `#FF3B00`.

## What's implemented (2026-05-02)
- [x] Multi-format upload (PDF, DOCX, TXT, MD) with size validation and async ingestion.
- [x] Ingestion pipeline with live status: queued → extracting → chunking → embedding → ready.
- [x] Hybrid retrieval: BM25 + dense-vector union → cross-encoder rerank → weighted final score.
- [x] Per-passage score explainability (BM25, Vector, Rerank, Final).
- [x] Keyword highlighting (stopword-filtered).
- [x] Optional Groq answer synthesis (llama-3.3-70b-versatile) with inline citations `[1]…[N]`.
- [x] Document library with deletion + chunk cleanup + index rebuild.
- [x] Stats panel (docs / chunks / embedding dim / model names / readiness).
- [x] ASCII-style progress bars & hard-border brutalist UI.
- [x] Full pytest suite (12/12 passed) + e2e frontend validation.

## Known constraints / backlog
- **P2 / Scale**: single-worker only (in-process index); no multi-process invalidation.
- **P2**: no pagination on `/api/documents` (capped at 500).
- **P2**: no concurrency limit on parallel ingestion jobs.
- **P1 idea**: surface Groq synthesis failures explicitly in the UI.
- **P1 idea**: per-document filter (search only within selected docs).
- **P2 idea**: migrate from `@app.on_event` to FastAPI lifespan API.

## Potential enhancement
- Shareable "answer snapshots" — one-click export of the synthesized answer + cited passages as a linkable HTML/MD artifact, great for distributing research findings across a team.

## Credentials
- Groq API key configured in `/app/backend/.env` (`GROQ_API_KEY`). Model: `llama-3.3-70b-versatile`.

## Next action items
- Await user testing / feedback.
- Potential follow-ups: per-document filter, pagination, share/export of answers, multi-worker-safe index (e.g., FAISS persisted to disk).
