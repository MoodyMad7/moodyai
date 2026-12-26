"""Local file & image upload handling with strict validation and PDF text extraction."""

from __future__ import annotations

import base64
import mimetypes
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import UPLOADS_DIR

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB per file
MAX_EXTRACTED_CHARS = 24000

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
TEXT_EXTS = {
    ".txt", ".md", ".markdown", ".csv", ".tsv", ".json", ".yaml", ".yml",
    ".xml", ".html", ".htm", ".css", ".js", ".mjs", ".ts", ".tsx", ".jsx",
    ".py", ".java", ".c", ".cpp", ".h", ".cs", ".go", ".rs", ".rb", ".php",
    ".sql", ".sh", ".ps1", ".bat", ".ini", ".toml", ".env", ".log", ".svg",
}
ALLOWED_EXTS = IMAGE_EXTS | TEXT_EXTS | {".pdf"}

SAFE_UPLOAD_RE = re.compile(r"^[a-zA-Z0-9._-]+$")


def _safe_stem(name: str) -> str:
    stem = Path(name).stem
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", stem).strip("-")
    return cleaned[:40] or "file"


def _extract_pdf_text(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    chunks: list[str] = []
    total = 0
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = (page.extract_text() or "").strip()
        except Exception:
            text = ""
        if text:
            part = f"[Page {idx}]\n{text}"
            chunks.append(part)
            total += len(part)
            if total >= MAX_EXTRACTED_CHARS:
                break
    combined = "\n\n".join(chunks)
    if len(combined) > MAX_EXTRACTED_CHARS:
        return combined[:MAX_EXTRACTED_CHARS] + "\n…(truncated)"
    return combined or "(No selectable text found in this PDF.)"


def save_upload(original_name: str, data: bytes, content_type: str | None = None) -> dict[str, Any]:
    """Save an uploaded image or reference document locally inside UPLOADS_DIR."""
    if not data:
        raise ValueError("Uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError(f"File exceeds the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit.")

    safe_original = Path(original_name.replace("\\", "/")).name or "upload.bin"
    ext = Path(safe_original).suffix.lower()
    if ext not in ALLOWED_EXTS:
        # Try inferring from MIME type for pasted images
        if content_type:
            guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
            if guessed == ".jpe":
                guessed = ".jpg"
            if guessed and guessed.lower() in ALLOWED_EXTS:
                ext = guessed.lower()
    if ext not in ALLOWED_EXTS:
        raise ValueError(
            f"Unsupported file type '{ext or 'unknown'}'. Allowed: images (png/jpg/webp/gif), "
            "PDFs, Markdown, CSV, JSON, code, and plain text files."
        )

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    stored_name = f"{stamp}-{_safe_stem(safe_original)}-{uuid.uuid4().hex[:6]}{ext}"
    out_path = (UPLOADS_DIR / stored_name).resolve()
    if not out_path.is_relative_to(UPLOADS_DIR.resolve()):
        raise ValueError("Invalid upload path.")
    out_path.write_bytes(data)

    mime = content_type or mimetypes.guess_type(stored_name)[0] or "application/octet-stream"
    kind = "image" if ext in IMAGE_EXTS else "pdf" if ext == ".pdf" else "text"

    preview_text = ""
    if kind == "pdf":
        try:
            preview_text = _extract_pdf_text(out_path)
        except Exception as exc:
            preview_text = f"(Could not extract PDF text: {exc})"
    elif kind == "text":
        raw_text = data.decode("utf-8", errors="replace")
        preview_text = (
            raw_text[:MAX_EXTRACTED_CHARS] + "\n…(truncated)"
            if len(raw_text) > MAX_EXTRACTED_CHARS
            else raw_text
        )

    return {
        "id": uuid.uuid4().hex,
        "filename": stored_name,
        "original_name": safe_original,
        "kind": kind,
        "mime_type": mime,
        "size_bytes": len(data),
        "url": f"/uploads/{stored_name}",
        "extracted_text": preview_text,
    }


def resolve_upload_path(filename: str) -> Path:
    if not filename or not SAFE_UPLOAD_RE.match(filename) or ".." in filename:
        raise FileNotFoundError("File not found.")
    path = (UPLOADS_DIR / filename).resolve()
    if not path.is_relative_to(UPLOADS_DIR.resolve()) or not path.exists():
        raise FileNotFoundError("File not found.")
    return path


def load_image_base64(filename: str) -> tuple[str, str]:
    """Return (base64_data, mime_type) for an uploaded image stored locally."""
    path = resolve_upload_path(filename)
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return b64, mime
