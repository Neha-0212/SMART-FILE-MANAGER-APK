"""Document extraction for PDF, DOCX, TXT."""
from __future__ import annotations

import io
from pypdf import PdfReader
from docx import Document


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    if name.endswith(".pdf"):
        return _extract_pdf(data)
    if name.endswith(".docx"):
        return _extract_docx(data)
    if name.endswith(".txt") or name.endswith(".md"):
        return data.decode("utf-8", errors="replace")
    raise ValueError(f"Unsupported file type: {filename}")


def _extract_pdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    parts: list[str] = []
    for i, page in enumerate(reader.pages):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        if text.strip():
            parts.append(f"[[page:{i + 1}]]\n{text}")
    return "\n\n".join(parts)


def _extract_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> list[dict]:
    """Return list of {text, page} chunks. Uses word-based windowing."""
    if not text.strip():
        return []

    # Track page markers inserted during extraction
    lines = text.split("\n")
    current_page = 1
    clean_parts: list[tuple[str, int]] = []  # (line, page)
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[[page:") and stripped.endswith("]]"):
            try:
                current_page = int(stripped[7:-2])
            except ValueError:
                pass
            continue
        clean_parts.append((line, current_page))

    # Flatten into words with page tracking
    tokens: list[tuple[str, int]] = []
    for line, pg in clean_parts:
        for word in line.split():
            tokens.append((word, pg))

    if not tokens:
        return []

    chunks: list[dict] = []
    step = max(1, chunk_size - overlap)
    for start in range(0, len(tokens), step):
        window = tokens[start : start + chunk_size]
        if not window:
            break
        words = [w for w, _ in window]
        page = window[0][1]
        chunks.append({"text": " ".join(words), "page": page})
        if start + chunk_size >= len(tokens):
            break
    return chunks
