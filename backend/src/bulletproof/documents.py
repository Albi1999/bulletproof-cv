"""Plain text from the documents people usually have about their work."""

from __future__ import annotations

import io
from pathlib import Path

from docx import Document
from pypdf import PdfReader

TEXT = {".md", ".markdown", ".txt", ".rst", ".tex", ".csv", ".json", ".yaml", ".yml", ".html"}
SUPPORTED = TEXT | {".pdf", ".docx"}
MAX_BYTES = 20 * 1024 * 1024


class DocumentError(Exception):
    pass


def pdf_text(data: bytes) -> str:
    return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)


def read_document(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED:
        raise DocumentError(f"{path.name}: unsupported type (use {', '.join(sorted(SUPPORTED))})")
    if path.stat().st_size > MAX_BYTES:
        raise DocumentError(f"{path.name}: larger than {MAX_BYTES // 1024 // 1024} MB")
    data = path.read_bytes()
    try:
        if suffix == ".pdf":
            text = pdf_text(data)
        elif suffix == ".docx":
            document = Document(io.BytesIO(data))
            cells = [c.text for t in document.tables for row in t.rows for c in row.cells]
            text = "\n".join([p.text for p in document.paragraphs] + cells)
        else:
            text = data.decode("utf-8", errors="replace")
    except Exception as exc:  # parsers raise many different types on damaged files
        raise DocumentError(f"{path.name}: could not be read ({type(exc).__name__})") from exc
    if not text.strip():
        raise DocumentError(f"{path.name}: no text found (a scanned document needs OCR first)")
    return text


def chunks(text: str, size: int = 24_000, overlap: int = 800) -> list[str]:
    """Split on paragraph boundaries when possible, so quotes stay whole."""
    parts, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            cut = text.rfind("\n\n", start + size // 2, end)
            end = cut if cut > 0 else end
        parts.append(text[start:end])
        if end == len(text):
            break
        start = max(end - overlap, start + 1)
    return parts
