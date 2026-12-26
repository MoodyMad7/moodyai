"""Local SQLite persistence for MoodyAI conversations, messages, and generated images."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from .config import DB_FILE


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def _conn() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with _conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                is_admin INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                title TEXT NOT NULL,
                mood TEXT NOT NULL DEFAULT 'warm',
                pinned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                provider TEXT,
                model TEXT,
                tool_events TEXT NOT NULL DEFAULT '[]',
                images TEXT NOT NULL DEFAULT '[]',
                videos TEXT NOT NULL DEFAULT '[]',
                attachments TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS prompt_templates (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'General',
                prompt TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS generated_images (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL UNIQUE,
                prompt TEXT NOT NULL,
                aspect_ratio TEXT NOT NULL DEFAULT '1:1',
                model TEXT NOT NULL,
                conversation_id TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS generated_videos (
                id TEXT PRIMARY KEY,
                request_id TEXT,
                status_url TEXT,
                cancel_url TEXT,
                filename TEXT,
                remote_url TEXT,
                status TEXT NOT NULL DEFAULT 'queued',
                error TEXT,
                prompt TEXT NOT NULL,
                aspect_ratio TEXT NOT NULL DEFAULT '16:9',
                duration INTEGER NOT NULL DEFAULT 5,
                resolution TEXT NOT NULL DEFAULT '720p',
                model TEXT NOT NULL,
                conversation_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_messages_conv
                ON messages(conversation_id, created_at);
            """
        )
        # Safe migrations for existing databases
        conv_cols = {r["name"] for r in conn.execute("PRAGMA table_info(conversations)").fetchall()}
        if "pinned" not in conv_cols:
            conn.execute("ALTER TABLE conversations ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
        if "user_id" not in conv_cols:
            conn.execute("ALTER TABLE conversations ADD COLUMN user_id TEXT")
        for tbl in ("generated_images", "generated_videos", "prompt_templates"):
            tcols = {r["name"] for r in conn.execute(f"PRAGMA table_info({tbl})").fetchall()}
            if "user_id" not in tcols:
                conn.execute(f"ALTER TABLE {tbl} ADD COLUMN user_id TEXT")
        msg_cols = {r["name"] for r in conn.execute("PRAGMA table_info(messages)").fetchall()}
        if "videos" not in msg_cols:
            conn.execute("ALTER TABLE messages ADD COLUMN videos TEXT NOT NULL DEFAULT '[]'")
        if "attachments" not in msg_cols:
            conn.execute("ALTER TABLE messages ADD COLUMN attachments TEXT NOT NULL DEFAULT '[]'")

        # Seed default prompt library templates once
        count = conn.execute("SELECT COUNT(*) FROM prompt_templates").fetchone()[0]
        if count == 0:
            _seed_prompts_for(conn, None)


def _seed_prompts_for(conn: sqlite3.Connection, user_id: str | None) -> None:
    now = _now_iso()
    starters = [
        ("Summarize attached file", "Files", "Read the attached document/file and give me a crisp executive summary, 5 key takeaways, and any action items."),
        ("Explain like a mentor", "Learning", "Explain this topic from first principles using a simple everyday analogy, then go one layer deeper:"),
        ("Debug & improve code", "Coding", "Review the attached/pasted code for bugs, edge cases, and readability improvements. Show the fixed version clearly:"),
        ("Research with sources", "Online", "Use web_search to look up the latest facts on this topic and cite every source link clearly:"),
        ("Save structured note", "Notes", "Turn the following thoughts into a clean Markdown note and save it locally with create_note:"),
        ("Cinematic image prompt", "Studio", "Generate a richly lit, photorealistic cinematic image of:"),
        ("5s video shot", "Studio", "Generate a 5-second cinematic video with smooth camera motion of:"),
    ]
    for title, category, prompt in starters:
        conn.execute(
            "INSERT INTO prompt_templates (id, user_id, title, category, prompt, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (uuid.uuid4().hex, user_id, title, category, prompt, now),
        )


def count_users(include_guests: bool = False) -> int:
    with _conn() as conn:
        if include_guests:
            return int(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])
        return int(conn.execute("SELECT COUNT(*) FROM users WHERE email NOT LIKE '%@guest.local'").fetchone()[0])


def create_user(email: str, display_name: str, password_hash: str, is_guest: bool = False) -> dict[str, Any]:
    uid = uuid.uuid4().hex
    now = _now_iso()
    clean_name = display_name.strip()[:60] or email.split("@")[0]
    with _conn() as conn:
        # Reserve admin/owner strictly for the first real (non-guest) email account
        real_users_count = int(
            conn.execute("SELECT COUNT(*) FROM users WHERE email NOT LIKE '%@guest.local'").fetchone()[0]
        )
        is_admin = 1 if (not is_guest and real_users_count == 0) else 0
        conn.execute(
            "INSERT INTO users (id, email, display_name, password_hash, is_admin, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (uid, email, clean_name, password_hash, is_admin, now),
        )
        if is_admin:
            # First real email account inherits any legacy rows created before accounts existed
            for tbl in ("conversations", "generated_images", "generated_videos", "prompt_templates"):
                conn.execute(f"UPDATE {tbl} SET user_id = ? WHERE user_id IS NULL", (uid,))
        has_prompts = int(conn.execute("SELECT COUNT(*) FROM prompt_templates WHERE user_id = ?", (uid,)).fetchone()[0])
        if has_prompts == 0:
            _seed_prompts_for(conn, uid)
    return {
        "id": uid,
        "email": email,
        "display_name": clean_name,
        "password_hash": password_hash,
        "is_admin": bool(is_admin),
        "is_guest": bool(is_guest),
        "created_at": now,
    }


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email,)).fetchone()
    if not row:
        return None
    item = dict(row)
    item["is_admin"] = bool(item["is_admin"])
    return item


def create_session(token: str, user_id: str, expires_at: str) -> None:
    now = _now_iso()
    with _conn() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
            (token, user_id, expires_at, now),
        )


def get_user_by_session(token: str) -> dict[str, Any] | None:
    now = _now_iso()
    with _conn() as conn:
        row = conn.execute(
            """
            SELECT u.*, s.expires_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
        if not row:
            return None
        if str(row["expires_at"]) < now:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            return None
    item = dict(row)
    item["is_admin"] = bool(item["is_admin"])
    return item


def delete_session(token: str) -> None:
    with _conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def list_conversations(query: str = "", user_id: str | None = None) -> list[dict[str, Any]]:
    q = query.strip().lower()
    with _conn() as conn:
        params: list[Any] = []
        where: list[str] = []
        if user_id is not None:
            where.append("c.user_id = ?")
            params.append(user_id)
        if q:
            like = f"%{q}%"
            where.append(
                "(LOWER(c.title) LIKE ? OR EXISTS ("
                "SELECT 1 FROM messages mm WHERE mm.conversation_id = c.id AND LOWER(mm.content) LIKE ?))"
            )
            params.extend([like, like])
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        rows = conn.execute(
            f"""
            SELECT c.id, c.user_id, c.title, c.mood, c.pinned, c.created_at, c.updated_at,
                   COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN messages m ON m.conversation_id = c.id
            {where_sql}
            GROUP BY c.id
            ORDER BY c.pinned DESC, c.updated_at DESC
            """,
            tuple(params),
        ).fetchall()
    return [{**dict(r), "pinned": bool(r["pinned"])} for r in rows]


def create_conversation(title: str = "New Chat", mood: str = "warm", user_id: str | None = None) -> dict[str, Any]:
    cid = uuid.uuid4().hex
    now = _now_iso()
    with _conn() as conn:
        conn.execute(
            "INSERT INTO conversations (id, user_id, title, mood, pinned, created_at, updated_at) VALUES (?, ?, ?, ?, 0, ?, ?)",
            (cid, user_id, title.strip()[:80] or "New Chat", mood, now, now),
        )
    return {"id": cid, "user_id": user_id, "title": title.strip()[:80] or "New Chat", "mood": mood, "pinned": False, "created_at": now, "updated_at": now, "message_count": 0}


def get_conversation(conversation_id: str, user_id: str | None = None) -> dict[str, Any] | None:
    with _conn() as conn:
        if user_id is not None:
            row = conn.execute("SELECT * FROM conversations WHERE id = ? AND user_id = ?", (conversation_id, user_id)).fetchone()
        else:
            row = conn.execute("SELECT * FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
    if not row:
        return None
    item = dict(row)
    item["pinned"] = bool(item.get("pinned"))
    return item


def update_conversation(
    conversation_id: str,
    title: str | None = None,
    mood: str | None = None,
    pinned: bool | None = None,
    user_id: str | None = None,
) -> dict[str, Any] | None:
    existing = get_conversation(conversation_id, user_id=user_id)
    if not existing:
        return None
    new_title = (title.strip()[:80] if title and title.strip() else existing["title"])
    new_mood = mood or existing["mood"]
    new_pinned = 1 if (pinned if pinned is not None else existing["pinned"]) else 0
    now = _now_iso()
    with _conn() as conn:
        conn.execute(
            "UPDATE conversations SET title = ?, mood = ?, pinned = ?, updated_at = ? WHERE id = ?",
            (new_title, new_mood, new_pinned, now, conversation_id),
        )
    return get_conversation(conversation_id, user_id=user_id)


def delete_conversation(conversation_id: str, user_id: str | None = None) -> bool:
    with _conn() as conn:
        if user_id is not None:
            cur = conn.execute("DELETE FROM conversations WHERE id = ? AND user_id = ?", (conversation_id, user_id))
        else:
            cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
    return cur.rowcount > 0


def list_messages(conversation_id: str) -> list[dict[str, Any]]:
    with _conn() as conn:
        rows = conn.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC, rowid ASC",
            (conversation_id,),
        ).fetchall()
    result: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        item["tool_events"] = json.loads(item["tool_events"] or "[]")
        item["images"] = json.loads(item["images"] or "[]")
        item["videos"] = json.loads(item.get("videos") or "[]")
        item["attachments"] = json.loads(item.get("attachments") or "[]")
        result.append(item)
    return result


def add_message(
    conversation_id: str,
    role: str,
    content: str,
    provider: str | None = None,
    model: str | None = None,
    tool_events: list[dict[str, Any]] | None = None,
    images: list[dict[str, Any]] | None = None,
    videos: list[dict[str, Any]] | None = None,
    attachments: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    mid = uuid.uuid4().hex
    now = _now_iso()
    events_json = json.dumps(tool_events or [])
    images_json = json.dumps(images or [])
    videos_json = json.dumps(videos or [])
    att_json = json.dumps(attachments or [])
    with _conn() as conn:
        conn.execute(
            """
            INSERT INTO messages (
                id, conversation_id, role, content, provider, model,
                tool_events, images, videos, attachments, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (mid, conversation_id, role, content, provider, model, events_json, images_json, videos_json, att_json, now),
        )
        conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conversation_id))
    return {
        "id": mid,
        "conversation_id": conversation_id,
        "role": role,
        "content": content,
        "provider": provider,
        "model": model,
        "tool_events": tool_events or [],
        "images": images or [],
        "videos": videos or [],
        "attachments": attachments or [],
        "created_at": now,
    }


def delete_last_assistant_message(conversation_id: str) -> bool:
    with _conn() as conn:
        row = conn.execute(
            "SELECT id, role FROM messages WHERE conversation_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1",
            (conversation_id,),
        ).fetchone()
        if not row or row["role"] != "assistant":
            return False
        conn.execute("DELETE FROM messages WHERE id = ?", (row["id"],))
        return True


def record_generated_image(
    filename: str,
    prompt: str,
    aspect_ratio: str,
    model: str,
    conversation_id: str | None = None,
    user_id: str | None = None,
) -> dict[str, Any]:
    iid = uuid.uuid4().hex
    now = _now_iso()
    with _conn() as conn:
        conn.execute(
            """
            INSERT INTO generated_images (id, user_id, filename, prompt, aspect_ratio, model, conversation_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (iid, user_id, filename, prompt, aspect_ratio, model, conversation_id, now),
        )
    return {
        "id": iid,
        "user_id": user_id,
        "filename": filename,
        "url": f"/generated/{filename}",
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "model": model,
        "conversation_id": conversation_id,
        "created_at": now,
    }


def list_generated_images(user_id: str | None = None) -> list[dict[str, Any]]:
    with _conn() as conn:
        if user_id is not None:
            rows = conn.execute(
                "SELECT * FROM generated_images WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM generated_images ORDER BY created_at DESC").fetchall()
    return [{**dict(r), "url": f"/generated/{r['filename']}"} for r in rows]


def delete_generated_image(image_id: str, user_id: str | None = None) -> str | None:
    with _conn() as conn:
        if user_id is not None:
            row = conn.execute("SELECT filename FROM generated_images WHERE id = ? AND user_id = ?", (image_id, user_id)).fetchone()
        else:
            row = conn.execute("SELECT filename FROM generated_images WHERE id = ?", (image_id,)).fetchone()
        if not row:
            return None
        conn.execute("DELETE FROM generated_images WHERE id = ?", (image_id,))
    return str(row["filename"])


def _format_video(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    item = dict(row)
    item["url"] = f"/generated-videos/{item['filename']}" if item.get("filename") else None
    return item


def create_video_job(
    request_id: str | None,
    status_url: str | None,
    cancel_url: str | None,
    prompt: str,
    aspect_ratio: str,
    duration: int,
    resolution: str,
    model: str,
    status: str = "queued",
    filename: str | None = None,
    remote_url: str | None = None,
    conversation_id: str | None = None,
) -> dict[str, Any]:
    vid = uuid.uuid4().hex
    now = _now_iso()
    with _conn() as conn:
        conn.execute(
            """
            INSERT INTO generated_videos (
                id, request_id, status_url, cancel_url, filename, remote_url,
                status, error, prompt, aspect_ratio, duration, resolution, model,
                conversation_id, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                vid, request_id, status_url, cancel_url, filename, remote_url,
                status, prompt, aspect_ratio, duration, resolution, model,
                conversation_id, now, now,
            ),
        )
    return get_video_job(vid)  # type: ignore[return-value]


def get_video_job(video_id: str) -> dict[str, Any] | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM generated_videos WHERE id = ?", (video_id,)).fetchone()
    return _format_video(row) if row else None


def update_video_job(
    video_id: str,
    *,
    status: str | None = None,
    filename: str | None = None,
    remote_url: str | None = None,
    error: str | None = None,
) -> dict[str, Any] | None:
    existing = get_video_job(video_id)
    if not existing:
        return None
    now = _now_iso()
    with _conn() as conn:
        conn.execute(
            """
            UPDATE generated_videos
            SET status = ?, filename = ?, remote_url = ?, error = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                status if status is not None else existing["status"],
                filename if filename is not None else existing["filename"],
                remote_url if remote_url is not None else existing["remote_url"],
                error if error is not None else existing["error"],
                now,
                video_id,
            ),
        )
    return get_video_job(video_id)


def list_generated_videos() -> list[dict[str, Any]]:
    with _conn() as conn:
        rows = conn.execute("SELECT * FROM generated_videos ORDER BY created_at DESC").fetchall()
    return [_format_video(r) for r in rows]


def delete_generated_video(video_id: str) -> str | None:
    with _conn() as conn:
        row = conn.execute("SELECT filename FROM generated_videos WHERE id = ?", (video_id,)).fetchone()
        if not row:
            return None
        conn.execute("DELETE FROM generated_videos WHERE id = ?", (video_id,))
    return str(row["filename"]) if row["filename"] else None


def list_prompt_templates(user_id: str | None = None) -> list[dict[str, Any]]:
    with _conn() as conn:
        if user_id is not None:
            rows = conn.execute(
                "SELECT * FROM prompt_templates WHERE user_id = ? ORDER BY category ASC, title ASC",
                (user_id,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM prompt_templates ORDER BY category ASC, title ASC").fetchall()
    return [dict(r) for r in rows]


def create_prompt_template(title: str, prompt: str, category: str = "General", user_id: str | None = None) -> dict[str, Any]:
    pid = uuid.uuid4().hex
    now = _now_iso()
    clean_title = title.strip()[:80] or "Untitled Prompt"
    clean_cat = category.strip()[:30] or "General"
    with _conn() as conn:
        conn.execute(
            "INSERT INTO prompt_templates (id, user_id, title, category, prompt, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (pid, user_id, clean_title, clean_cat, prompt.strip(), now),
        )
    return {"id": pid, "user_id": user_id, "title": clean_title, "category": clean_cat, "prompt": prompt.strip(), "created_at": now}


def delete_prompt_template(template_id: str, user_id: str | None = None) -> bool:
    with _conn() as conn:
        if user_id is not None:
            cur = conn.execute("DELETE FROM prompt_templates WHERE id = ? AND user_id = ?", (template_id, user_id))
        else:
            cur = conn.execute("DELETE FROM prompt_templates WHERE id = ?", (template_id,))
    return cur.rowcount > 0
