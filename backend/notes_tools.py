"""Sandboxed local file & note management tools for MoodyAI.

All note operations are strictly confined to NOTES_DIR with path traversal checks.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import NOTES_DIR


def _slugify(title: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9\s_-]+", "", title.strip().lower())
    cleaned = re.sub(r"[\s_-]+", "-", cleaned).strip("-")
    return cleaned[:64] or "untitled-note"


def _root_for(user_id: str | None = None) -> Path:
    if not user_id:
        NOTES_DIR.mkdir(parents=True, exist_ok=True)
        return NOTES_DIR
    safe_uid = re.sub(r"[^a-zA-Z0-9]", "", user_id)[:16] or "user"
    folder = (NOTES_DIR / f"u_{safe_uid}").resolve()
    if not folder.is_relative_to(NOTES_DIR.resolve()):
        raise ValueError("Invalid user notes directory.")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _safe_path(filename: str, user_id: str | None = None) -> Path:
    """Ensure a filename resolves strictly inside the user's local notes folder."""
    root = _root_for(user_id).resolve()
    name = filename.strip().replace("\\", "/").split("/")[-1]
    if not name or name in (".", ".."):
        raise ValueError("Invalid note filename.")
    if not name.lower().endswith((".md", ".txt")):
        name = f"{_slugify(name)}.md"
    resolved = (root / name).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("Access outside the local notes folder is not allowed.")
    return resolved


def _extract_title_and_tags(content: str, fallback: str) -> tuple[str, list[str]]:
    title = fallback
    tags: list[str] = []
    lines = content.splitlines()
    for line in lines[:8]:
        stripped = line.strip()
        if stripped.startswith("# ") and title == fallback:
            title = stripped[2:].strip() or fallback
        elif stripped.lower().startswith("tags:"):
            raw_tags = stripped[5:].strip()
            tags = [t.strip().lstrip("#") for t in re.split(r"[,;]", raw_tags) if t.strip()]
    return title, tags


def _resolve_note(name_or_title: str, user_id: str | None = None) -> Path:
    """Locate a note by exact filename, slug, or title match."""
    raw = name_or_title.strip()
    if not raw:
        raise ValueError("Please provide a note title or filename.")

    direct = _safe_path(raw, user_id)
    if direct.exists():
        return direct

    slug_candidate = _safe_path(f"{_slugify(raw)}.md", user_id)
    if slug_candidate.exists():
        return slug_candidate

    target_lower = raw.lower()
    for path in _root_for(user_id).iterdir():
        if path.is_file() and path.suffix.lower() in (".md", ".txt"):
            if path.stem.lower() == target_lower:
                return path
            try:
                content = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            title, _ = _extract_title_and_tags(content, path.stem)
            if title.lower() == target_lower:
                return path

    raise FileNotFoundError(f"Note '{name_or_title}' was not found.")


def _note_summary(path: Path) -> dict[str, Any]:
    content = path.read_text(encoding="utf-8", errors="replace")
    title, tags = _extract_title_and_tags(content, path.stem.replace("-", " ").title())
    stat = path.stat()
    snippet = " ".join(
        line.strip()
        for line in content.splitlines()
        if line.strip() and not line.strip().startswith("#") and not line.strip().lower().startswith("tags:")
    )
    return {
        "filename": path.name,
        "title": title,
        "tags": tags,
        "snippet": (snippet[:160] + "…") if len(snippet) > 160 else snippet,
        "size_bytes": stat.st_size,
        "updated_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
    }


def list_notes(user_id: str | None = None) -> list[dict[str, Any]]:
    root = _root_for(user_id)
    items: list[dict[str, Any]] = []
    for path in root.iterdir():
        if path.is_file() and path.suffix.lower() in (".md", ".txt"):
            try:
                items.append(_note_summary(path))
            except OSError:
                continue
    items.sort(key=lambda x: x["updated_at"], reverse=True)
    return items


def create_note(title: str, content: str, tags: list[str] | None = None, user_id: str | None = None) -> dict[str, Any]:
    clean_title = title.strip() or "Untitled Note"
    base_slug = _slugify(clean_title)
    path = _safe_path(f"{base_slug}.md", user_id)
    counter = 2
    while path.exists():
        path = _safe_path(f"{base_slug}-{counter}.md", user_id)
        counter += 1

    body = content.strip()
    header_parts = [f"# {clean_title}"]
    if tags:
        clean_tags = [t.strip().lstrip("#") for t in tags if str(t).strip()]
        if clean_tags:
            header_parts.append(f"Tags: {', '.join(clean_tags)}")
    full_text = "\n".join(header_parts) + ("\n\n" + body + "\n" if body else "\n")
    path.write_text(full_text, encoding="utf-8")
    return {**_note_summary(path), "content": full_text}


def read_note(name_or_title: str, user_id: str | None = None) -> dict[str, Any]:
    path = _resolve_note(name_or_title, user_id)
    content = path.read_text(encoding="utf-8", errors="replace")
    return {**_note_summary(path), "content": content}


def update_note(name_or_title: str, content: str, mode: str = "replace", user_id: str | None = None) -> dict[str, Any]:
    path = _resolve_note(name_or_title, user_id)
    existing = path.read_text(encoding="utf-8", errors="replace")
    if mode == "append":
        new_text = existing.rstrip() + "\n\n" + content.strip() + "\n"
    else:
        new_text = content.rstrip() + "\n"
    path.write_text(new_text, encoding="utf-8")
    return {**_note_summary(path), "content": new_text}


def delete_note(name_or_title: str, user_id: str | None = None) -> dict[str, Any]:
    path = _resolve_note(name_or_title, user_id)
    filename = path.name
    path.unlink()
    return {"deleted": True, "filename": filename}


def search_notes(query: str, user_id: str | None = None) -> list[dict[str, Any]]:
    q = query.strip().lower()
    if not q:
        return list_notes(user_id)
    terms = [t for t in q.split() if t]
    matches: list[tuple[int, dict[str, Any]]] = []
    for path in _root_for(user_id).iterdir():
        if not (path.is_file() and path.suffix.lower() in (".md", ".txt")):
            continue
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        haystack_name = path.stem.lower()
        haystack_body = content.lower()
        score = 0
        for term in terms:
            if term in haystack_name:
                score += 5
            score += haystack_body.count(term)
        if score > 0:
            summary = _note_summary(path)
            # Build a focused snippet around the first match
            idx = haystack_body.find(terms[0])
            if idx >= 0:
                start = max(0, idx - 50)
                end = min(len(content), idx + 110)
                snippet = content[start:end].replace("\n", " ").strip()
                if start > 0:
                    snippet = "…" + snippet
                if end < len(content):
                    snippet = snippet + "…"
                summary["snippet"] = snippet
            matches.append((score, summary))
    matches.sort(key=lambda item: item[0], reverse=True)
    return [m[1] for m in matches]


# Unified tool specifications (OpenAI / Anthropic / Ollama compatible)
TOOL_SPECS: list[dict[str, Any]] = [
    {
        "name": "list_notes",
        "description": "List all local notes saved in the user's private MoodyAI notes folder.",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
    {
        "name": "create_note",
        "description": "Create a new markdown note saved locally on the user's computer.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Short, clear title for the note."},
                "content": {"type": "string", "description": "Markdown body content of the note."},
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional tags to categorize the note.",
                },
            },
            "required": ["title", "content"],
        },
    },
    {
        "name": "read_note",
        "description": "Read the full contents of a local note by title or filename.",
        "parameters": {
            "type": "object",
            "properties": {
                "name_or_title": {"type": "string", "description": "Exact filename or title of the note."},
            },
            "required": ["name_or_title"],
        },
    },
    {
        "name": "update_note",
        "description": "Update an existing local note by replacing its content or appending new text.",
        "parameters": {
            "type": "object",
            "properties": {
                "name_or_title": {"type": "string", "description": "Exact filename or title of the note."},
                "content": {"type": "string", "description": "New content to write or append."},
                "mode": {
                    "type": "string",
                    "enum": ["replace", "append"],
                    "description": "Use 'append' to add to the end, or 'replace' to overwrite the note.",
                },
            },
            "required": ["name_or_title", "content"],
        },
    },
    {
        "name": "search_notes",
        "description": "Search local notes by keyword across titles, tags, and content.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Keywords to search for."},
            },
            "required": ["query"],
        },
    },
    {
        "name": "delete_note",
        "description": "Delete a local note permanently from the user's notes folder.",
        "parameters": {
            "type": "object",
            "properties": {
                "name_or_title": {"type": "string", "description": "Exact filename or title of the note."},
            },
            "required": ["name_or_title"],
        },
    },
    {
        "name": "generate_image",
        "description": (
            "Generate an image using the user's configured official Google Gemini image API "
            "and save it locally in generated_images/. Use whenever the user asks to create, "
            "draw, paint, illustrate, or generate a photo/image."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "Rich, descriptive prompt specifying subject, style, lighting, mood, and composition.",
                },
                "aspect_ratio": {
                    "type": "string",
                    "enum": ["1:1", "16:9", "9:16", "4:3", "3:4"],
                    "description": "Aspect ratio of the generated image.",
                },
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "generate_video",
        "description": (
            "Submit an asynchronous video generation job using the user's configured official "
            "Higgsfield AI API. The UI automatically polls status and downloads the finished "
            "MP4 into generated_videos/. Use whenever the user asks to generate, animate, or "
            "create a video clip."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "Cinematic prompt describing subject, motion, camera movement, lighting, and atmosphere.",
                },
                "aspect_ratio": {
                    "type": "string",
                    "enum": ["16:9", "9:16", "1:1", "4:3", "3:4"],
                    "description": "Aspect ratio of the generated video.",
                },
                "duration": {
                    "type": "integer",
                    "description": "Clip length in seconds (typically 5 or 10).",
                },
                "resolution": {
                    "type": "string",
                    "enum": ["720p", "1080p"],
                    "description": "Video output resolution.",
                },
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "web_search",
        "description": (
            "Search the web using free, key-less public JSON APIs (DuckDuckGo Instant Answer & Wikipedia) "
            "when Online Mode is enabled. Returns titles, snippets, and source URLs."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keywords."},
                "max_results": {"type": "integer", "description": "Number of results (1-8)."},
            },
            "required": ["query"],
        },
    },
    {
        "name": "fetch_webpage",
        "description": (
            "Fetch readable text content from a public http(s) webpage URL when Online Mode is enabled. "
            "Private/internal/localhost addresses are blocked for security."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Full public URL starting with https:// or http://."},
            },
            "required": ["url"],
        },
    },
    {
        "name": "summarize_chat_to_file",
        "description": (
            "Save a structured Markdown summary file of the current conversation inside the user's "
            "local notes/ folder. Call this whenever the user asks to make, save, or create a "
            "file summarizing the chat."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Title for the summary file (e.g., 'Chat Summary - Project Ideas').",
                },
                "summary": {
                    "type": "string",
                    "description": "Well-structured Markdown summary covering key topics, decisions, takeaways, and next steps.",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional tags (defaults to ['summary', 'chat']).",
                },
            },
            "required": ["title", "summary"],
        },
    },
]
