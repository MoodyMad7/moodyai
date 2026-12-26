"""FastAPI server for MoodyAI — bound strictly to localhost (127.0.0.1)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import auth, notes_tools, providers, storage, tts, uploads
from .config import (
    GENERATED_DIR,
    MOOD_PRESETS,
    STATIC_DIR,
    VIDEOS_DIR,
    get_public_settings,
    load_settings,
    resolve_chat_provider,
    save_settings,
    update_env_keys,
)

storage.init_db()

app = FastAPI(title="MoodyAI", version="1.0.0", docs_url=None, redoc_url=None)


def _require_user(request: Request) -> dict[str, Any]:
    user = auth.get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Please sign in to continue.")
    return user


class AuthSignup(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=6, max_length=200)
    display_name: str = Field(default="", max_length=60)


class AuthLogin(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=1, max_length=200)

SAFE_IMAGE_RE = re.compile(r"^[a-zA-Z0-9._-]+\.(png|jpg|jpeg|webp)$")
SAFE_VIDEO_RE = re.compile(r"^[a-zA-Z0-9._-]+\.(mp4|webm|mov)$")


class SettingsUpdate(BaseModel):
    assistant_name: str | None = Field(default=None, max_length=40)
    provider: str | None = None
    strict_offline: bool | None = None
    web_search_enabled: bool | None = None
    mood: str | None = None
    custom_instructions: str | None = Field(default=None, max_length=4000)
    openai_model: str | None = Field(default=None, max_length=80)
    anthropic_model: str | None = Field(default=None, max_length=80)
    gemini_chat_model: str | None = Field(default=None, max_length=80)
    gemini_image_model: str | None = Field(default=None, max_length=80)
    openrouter_model: str | None = Field(default=None, max_length=120)
    groq_model: str | None = Field(default=None, max_length=100)
    higgsfield_video_model: str | None = Field(default=None, max_length=140)
    fal_video_model: str | None = Field(default=None, max_length=140)
    ollama_base_url: str | None = Field(default=None, max_length=200)
    ollama_model: str | None = Field(default=None, max_length=80)
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    voice_id: str | None = Field(default=None, max_length=80)
    voice_rate: float | None = Field(default=None, ge=0.65, le=1.5)
    voice_pitch: int | None = Field(default=None, ge=-25, le=25)
    speech_lang: str | None = Field(default=None, max_length=20)
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    openrouter_api_key: str | None = None
    groq_api_key: str | None = None
    higgsfield_api_key: str | None = None
    fal_key: str | None = None


class ConversationCreate(BaseModel):
    title: str = "New Chat"
    mood: str | None = None


class ConversationUpdate(BaseModel):
    title: str | None = None
    mood: str | None = None
    pinned: bool | None = None


class ChatRequest(BaseModel):
    conversation_id: str | None = None
    message: str = Field(default="", max_length=32000)
    mood: str | None = None
    attachments: list[dict[str, Any]] | None = None
    conversation_mode: bool = False
    action_mode: str | None = None


class PromptCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=80)
    category: str = Field(default="General", max_length=30)
    prompt: str = Field(..., min_length=1, max_length=4000)


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)
    voice_id: str | None = None
    rate: float = Field(default=1.0, ge=0.65, le=1.5)
    pitch: int = Field(default=0, ge=-25, le=25)
    lang: str | None = None


class PunctuateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)
    lang: str | None = None


class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=140)
    content: str = ""
    tags: list[str] | None = None


class NoteUpdate(BaseModel):
    content: str
    mode: str = "replace"


class ImageRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    aspect_ratio: str = "1:1"
    conversation_id: str | None = None
    reference_filename: str | None = None


class VideoRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    aspect_ratio: str = "16:9"
    duration: int = Field(default=5, ge=2, le=15)
    resolution: str = "720p"
    conversation_id: str | None = None


@app.get("/api/health")
async def health() -> dict[str, Any]:
    settings = load_settings()
    active_provider = resolve_chat_provider(settings)
    return {
        "status": "ok",
        "name": settings.get("assistant_name", "MoodyAI"),
        "active_provider": active_provider,
        "strict_offline": bool(settings.get("strict_offline")),
    }


@app.get("/api/auth/me")
async def auth_me(request: Request) -> dict[str, Any]:
    return {
        "user": auth.get_current_user(request),
        "has_users": storage.count_users() > 0,
    }


@app.post("/api/auth/signup")
async def auth_signup(body: AuthSignup, request: Request, response: Response) -> dict[str, Any]:
    try:
        email = auth.validate_email(body.email)
        pw_hash = auth.hash_password(body.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if storage.get_user_by_email(email):
        raise HTTPException(status_code=409, detail="An account with this email already exists. Please sign in.")

    user = storage.create_user(email=email, display_name=body.display_name, password_hash=pw_hash)
    token = auth.create_session(user["id"])
    auth.set_session_cookie(response, request, token)
    return {"user": auth.public_user(user)}


@app.post("/api/auth/login")
async def auth_login(body: AuthLogin, request: Request, response: Response) -> dict[str, Any]:
    email = auth.normalize_email(body.email)
    user = storage.get_user_by_email(email)
    if not user or not auth.verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = auth.create_session(user["id"])
    auth.set_session_cookie(response, request, token)
    return {"user": auth.public_user(user)}


@app.post("/api/auth/guest")
async def auth_guest(request: Request, response: Response) -> dict[str, Any]:
    existing = auth.get_current_user(request)
    if existing:
        return {"user": existing}
    user = auth.create_guest_user()
    token = auth.create_session(user["id"])
    auth.set_session_cookie(response, request, token)
    return {"user": auth.public_user(user)}


@app.post("/api/auth/logout")
async def auth_logout(request: Request, response: Response) -> dict[str, Any]:
    token = request.cookies.get(auth.SESSION_COOKIE)
    if token:
        storage.delete_session(token)
    auth.clear_session_cookie(response)
    return {"logged_out": True}


@app.get("/api/settings")
async def get_settings(request: Request) -> dict[str, Any]:
    user = _require_user(request)
    pub = get_public_settings()
    pub["active_provider"] = resolve_chat_provider(load_settings())
    pub["can_manage_keys"] = bool(user.get("is_admin"))
    if not user.get("is_admin"):
        for k in ("openai_key_preview", "anthropic_key_preview", "gemini_key_preview", "openrouter_key_preview", "groq_key_preview", "higgsfield_key_preview", "fal_key_preview"):
            pub[k] = ""
    return pub


@app.post("/api/settings")
async def update_settings(body: SettingsUpdate, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    updates = body.model_dump(exclude_none=True)
    key_updates: dict[str, str | None] = {}
    for k in ("openai_api_key", "anthropic_api_key", "gemini_api_key", "openrouter_api_key", "groq_api_key", "higgsfield_api_key", "fal_key"):
        if k in updates:
            key_updates[k] = updates.pop(k)

    if key_updates and not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only the account owner can update server API keys.")

    if "provider" in updates and updates["provider"] not in ("auto", "ollama", "openai", "anthropic", "gemini", "openrouter", "groq"):
        raise HTTPException(status_code=400, detail="Unsupported provider.")
    if "mood" in updates and updates["mood"] not in MOOD_PRESETS:
        raise HTTPException(status_code=400, detail="Unsupported mood preset.")

    if updates:
        if not user.get("is_admin"):
            # Non-admin accounts may change mood/voice/temp only
            allowed_member = {"mood", "voice_id", "voice_rate", "voice_pitch", "temperature"}
            updates = {k: v for k, v in updates.items() if k in allowed_member}
        if updates:
            save_settings(updates)
    if key_updates:
        update_env_keys(key_updates)

    pub = get_public_settings()
    pub["active_provider"] = resolve_chat_provider(load_settings())
    pub["can_manage_keys"] = bool(user.get("is_admin"))
    return pub


@app.get("/api/ollama/models")
async def ollama_models(request: Request, base_url: str | None = Query(default=None)) -> dict[str, Any]:
    _require_user(request)
    return await providers.list_ollama_models(base_url)


@app.get("/api/conversations")
async def list_conversations(request: Request, q: str = Query(default="")) -> dict[str, Any]:
    user = _require_user(request)
    return {"conversations": storage.list_conversations(query=q, user_id=user["id"])}


@app.post("/api/conversations")
async def create_conversation(body: ConversationCreate, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    settings = load_settings()
    mood = body.mood if body.mood in MOOD_PRESETS else settings.get("mood", "warm")
    return storage.create_conversation(title=body.title, mood=mood, user_id=user["id"])


@app.patch("/api/conversations/{conversation_id}")
async def patch_conversation(conversation_id: str, body: ConversationUpdate, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    if body.mood and body.mood not in MOOD_PRESETS:
        raise HTTPException(status_code=400, detail="Unsupported mood preset.")
    updated = storage.update_conversation(
        conversation_id, title=body.title, mood=body.mood, pinned=body.pinned, user_id=user["id"]
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return updated


@app.get("/api/conversations/{conversation_id}/export")
async def export_conversation(conversation_id: str, request: Request, format: str = Query(default="md")):
    user = _require_user(request)
    conv = storage.get_conversation(conversation_id, user_id=user["id"])
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = storage.list_messages(conversation_id)
    if format == "json":
        return JSONResponse(
            content={"conversation": conv, "messages": msgs},
            headers={"Content-Disposition": f'attachment; filename="moodyai-{conversation_id[:8]}.json"'},
        )
    lines = [f"# {conv['title']}", "", f"*Mood: {conv['mood']} · Exported from MoodyAI*", ""]
    for m in msgs:
        speaker = "You" if m["role"] == "user" else "MoodyAI"
        lines.append(f"## {speaker}")
        if m.get("attachments"):
            att_names = ", ".join(a.get("original_name") or a.get("filename", "file") for a in m["attachments"])
            lines.append(f"*Attachments: {att_names}*")
            lines.append("")
        lines.append(m["content"])
        lines.append("")
    return PlainTextResponse(
        content="\n".join(lines),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="moodyai-{conversation_id[:8]}.md"'},
    )


@app.post("/api/conversations/{conversation_id}/summarize")
async def summarize_conversation(conversation_id: str, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    conv = storage.get_conversation(conversation_id, user_id=user["id"])
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = storage.list_messages(conversation_id)
    if not msgs:
        raise HTTPException(status_code=400, detail="This chat has no messages to summarize yet.")
    note = await providers.summarize_conversation_to_note(conv, msgs, user_id=user["id"])
    return note


@app.get("/api/notes/{filename}/download")
async def download_note(filename: str, request: Request) -> FileResponse:
    user = _require_user(request)
    try:
        note = notes_tools.read_note(filename, user_id=user["id"])
        path = notes_tools._safe_path(note["filename"], user_id=user["id"])
        return FileResponse(path, media_type="text/markdown; charset=utf-8", filename=note["filename"])
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/conversations/{conversation_id}/regenerate")
async def regenerate_last(conversation_id: str, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    conv = storage.get_conversation(conversation_id, user_id=user["id"])
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    storage.delete_last_assistant_message(conversation_id)
    history = storage.list_messages(conversation_id)
    if not history:
        raise HTTPException(status_code=400, detail="No user message to regenerate from.")
    try:
        reply = await providers.run_chat(history, conversation_id=conversation_id, user_id=user["id"])
        assistant_msg = storage.add_message(
            conversation_id,
            role="assistant",
            content=reply["content"] or "(No text returned.)",
            provider=reply["provider"],
            model=reply["model"],
            tool_events=reply["tool_events"],
            images=reply["images"],
            videos=reply.get("videos", []),
        )
    except providers.ProviderError as exc:
        assistant_msg = storage.add_message(
            conversation_id,
            role="assistant",
            content=str(exc),
            provider="system",
            model="notice",
        )
    return {"conversation": storage.get_conversation(conversation_id, user_id=user["id"]), "assistant_message": assistant_msg}


@app.delete("/api/conversations/{conversation_id}")
async def remove_conversation(conversation_id: str, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    if not storage.delete_conversation(conversation_id, user_id=user["id"]):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"deleted": True}


@app.get("/api/conversations/{conversation_id}/messages")
async def get_messages(conversation_id: str, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    conv = storage.get_conversation(conversation_id, user_id=user["id"])
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"conversation": conv, "messages": storage.list_messages(conversation_id)}


@app.post("/api/chat")
async def chat(body: ChatRequest, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    text = body.message.strip()
    raw_atts = body.attachments or []
    if not text and not raw_atts:
        raise HTTPException(status_code=400, detail="Message or attachment cannot be empty.")

    safe_atts: list[dict[str, Any]] = []
    for att in raw_atts[:8]:
        fname = str(att.get("filename") or "")
        try:
            uploads.resolve_upload_path(fname)
            safe_atts.append({
                "id": att.get("id") or "",
                "filename": fname,
                "original_name": str(att.get("original_name") or fname)[:120],
                "kind": att.get("kind") if att.get("kind") in ("image", "pdf", "text") else "text",
                "mime_type": str(att.get("mime_type") or ""),
                "size_bytes": int(att.get("size_bytes") or 0),
                "url": f"/uploads/{fname}",
                "extracted_text": str(att.get("extracted_text") or "")[:24000],
            })
        except FileNotFoundError:
            continue

    settings = load_settings()
    if body.mood and body.mood in MOOD_PRESETS:
        save_settings({"mood": body.mood})
        settings = load_settings()

    label_src = text or (f"Attached {safe_atts[0]['original_name']}" if safe_atts else "New Chat")
    conv = storage.get_conversation(body.conversation_id, user_id=user["id"]) if body.conversation_id else None
    if not conv:
        auto_title = label_src[:52].replace("\n", " ").strip()
        if len(label_src) > 52:
            auto_title += "…"
        conv = storage.create_conversation(title=auto_title, mood=settings.get("mood", "warm"), user_id=user["id"])
    elif conv["title"] == "New Chat":
        auto_title = label_src[:52].replace("\n", " ").strip()
        if len(label_src) > 52:
            auto_title += "…"
        conv = storage.update_conversation(conv["id"], title=auto_title, mood=settings.get("mood", "warm"), user_id=user["id"]) or conv

    user_msg = storage.add_message(
        conv["id"], role="user", content=text or "(Attached files for reference)", attachments=safe_atts
    )
    history = storage.list_messages(conv["id"])

    try:
        reply = await providers.run_chat(
            history,
            conversation_id=conv["id"],
            conversation_mode=body.conversation_mode,
            user_id=user["id"],
            action_mode=body.action_mode,
        )
        assistant_msg = storage.add_message(
            conv["id"],
            role="assistant",
            content=reply["content"] or "(No text returned.)",
            provider=reply["provider"],
            model=reply["model"],
            tool_events=reply["tool_events"],
            images=reply["images"],
            videos=reply.get("videos", []),
        )
    except providers.ProviderError as exc:
        assistant_msg = storage.add_message(
            conv["id"],
            role="assistant",
            content=str(exc),
            provider="system",
            model="notice",
            tool_events=[],
            images=[],
            videos=[],
        )
    except Exception as exc:
        return JSONResponse(status_code=500, content={"error": f"Unexpected error: {exc}"})

    return {
        "conversation": storage.get_conversation(conv["id"], user_id=user["id"]),
        "user_message": user_msg,
        "assistant_message": assistant_msg,
    }


@app.get("/api/notes")
async def get_notes(request: Request) -> dict[str, Any]:
    user = _require_user(request)
    return {"notes": notes_tools.list_notes(user_id=user["id"])}


@app.get("/api/notes/search")
async def search_notes(request: Request, q: str = Query(default="")) -> dict[str, Any]:
    user = _require_user(request)
    return {"query": q, "notes": notes_tools.search_notes(q, user_id=user["id"])}


@app.post("/api/notes")
async def create_note(body: NoteCreate, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    try:
        return notes_tools.create_note(body.title, body.content, body.tags, user_id=user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/notes/{filename}")
async def read_note(filename: str, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    try:
        return notes_tools.read_note(filename, user_id=user["id"])
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/notes/{filename}")
async def update_note(filename: str, body: NoteUpdate, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    mode = body.mode if body.mode in ("replace", "append") else "replace"
    try:
        return notes_tools.update_note(filename, body.content, mode=mode, user_id=user["id"])
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/notes/{filename}")
async def delete_note(filename: str, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    try:
        return notes_tools.delete_note(filename, user_id=user["id"])
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/images")
async def list_images(request: Request) -> dict[str, Any]:
    user = _require_user(request)
    return {"images": storage.list_generated_images(user_id=user["id"])}


@app.post("/api/images/generate")
async def generate_image(body: ImageRequest, request: Request) -> dict[str, Any]:
    _require_user(request)
    try:
        record = await providers.generate_image_gemini(
            prompt=body.prompt,
            aspect_ratio=body.aspect_ratio,
            conversation_id=body.conversation_id,
            reference_filename=body.reference_filename,
        )
        return record
    except providers.ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/uploads")
async def upload_file(request: Request, file: UploadFile = File(...)) -> dict[str, Any]:
    _require_user(request)
    try:
        raw = await file.read()
        return uploads.save_upload(
            original_name=file.filename or "upload",
            data=raw,
            content_type=file.content_type,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/uploads/{filename}")
async def serve_upload(filename: str, request: Request) -> FileResponse:
    _require_user(request)
    try:
        path = uploads.resolve_upload_path(filename)
        return FileResponse(path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Upload not found.") from exc


@app.get("/api/prompts")
async def list_prompts(request: Request) -> dict[str, Any]:
    user = _require_user(request)
    return {"prompts": storage.list_prompt_templates(user_id=user["id"])}


@app.get("/api/voices")
async def get_voices() -> dict[str, Any]:
    return {"voices": tts.list_voices()}


@app.post("/api/tts")
async def text_to_speech(body: TTSRequest, request: Request) -> Response:
    _require_user(request)
    try:
        stream, actual_voice = await tts.open_mp3_stream(
            text=body.text,
            voice_id=body.voice_id,
            rate=body.rate,
            pitch=body.pitch,
            lang=body.lang,
        )
        return StreamingResponse(
            stream,
            media_type="audio/mpeg",
            headers={
                "X-MoodyAI-Voice": actual_voice,
                "Cache-Control": "no-store",
                "X-Accel-Buffering": "no",
            },
        )
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"TTS error: {exc}") from exc


@app.post("/api/voice/punctuate")
async def punctuate_voice(body: PunctuateRequest, request: Request) -> dict[str, Any]:
    _require_user(request)
    cleaned = await providers.punctuate_transcript(body.text, lang=body.lang)
    return {"text": cleaned}


@app.post("/api/prompts")
async def create_prompt(body: PromptCreate, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    return storage.create_prompt_template(body.title, body.prompt, body.category, user_id=user["id"])


@app.delete("/api/prompts/{template_id}")
async def delete_prompt(template_id: str, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    if not storage.delete_prompt_template(template_id, user_id=user["id"]):
        raise HTTPException(status_code=404, detail="Prompt template not found.")
    return {"deleted": True}


@app.delete("/api/images/{image_id}")
async def delete_image(image_id: str, request: Request) -> dict[str, Any]:
    user = _require_user(request)
    filename = storage.delete_generated_image(image_id, user_id=user["id"])
    if not filename:
        raise HTTPException(status_code=404, detail="Image not found.")
    if SAFE_IMAGE_RE.match(filename):
        target = (GENERATED_DIR / filename).resolve()
        if target.is_relative_to(GENERATED_DIR.resolve()) and target.exists():
            target.unlink()
    return {"deleted": True}


@app.get("/generated/{filename}")
async def serve_generated_image(filename: str, request: Request) -> FileResponse:
    _require_user(request)
    if not SAFE_IMAGE_RE.match(filename):
        raise HTTPException(status_code=404, detail="Image not found.")
    path = (GENERATED_DIR / filename).resolve()
    if not path.is_relative_to(GENERATED_DIR.resolve()) or not path.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    return FileResponse(path)


@app.get("/api/videos")
async def list_videos(request: Request) -> dict[str, Any]:
    _require_user(request)
    return {"videos": storage.list_generated_videos()}


@app.post("/api/videos/generate")
async def generate_video(body: VideoRequest, request: Request) -> dict[str, Any]:
    _require_user(request)
    try:
        return await providers.submit_video_higgsfield(
            prompt=body.prompt,
            aspect_ratio=body.aspect_ratio,
            duration=body.duration,
            resolution=body.resolution,
            conversation_id=body.conversation_id,
        )
    except providers.ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/videos/{video_id}/status")
async def video_status(video_id: str, request: Request) -> dict[str, Any]:
    _require_user(request)
    try:
        return await providers.poll_video_higgsfield(video_id)
    except providers.ProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete("/api/videos/{video_id}")
async def delete_video(video_id: str, request: Request) -> dict[str, Any]:
    _require_user(request)
    if not storage.get_video_job(video_id):
        raise HTTPException(status_code=404, detail="Video not found.")
    filename = storage.delete_generated_video(video_id)
    if filename and SAFE_VIDEO_RE.match(filename):
        target = (VIDEOS_DIR / filename).resolve()
        if target.is_relative_to(VIDEOS_DIR.resolve()) and target.exists():
            target.unlink()
    return {"deleted": True}


@app.get("/generated-videos/{filename}")
async def serve_generated_video(filename: str, request: Request) -> FileResponse:
    _require_user(request)
    if not SAFE_VIDEO_RE.match(filename):
        raise HTTPException(status_code=404, detail="Video not found.")
    path = (VIDEOS_DIR / filename).resolve()
    if not path.is_relative_to(VIDEOS_DIR.resolve()) or not path.exists():
        raise HTTPException(status_code=404, detail="Video not found.")
    return FileResponse(path)


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def index() -> FileResponse:
    index_file = Path(STATIC_DIR) / "index.html"
    return FileResponse(index_file)
