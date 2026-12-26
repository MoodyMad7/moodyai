"""Official, Terms-of-Service-compliant AI provider adapters for MoodyAI.

Supported backends (NO consumer web scraping or reverse engineering):
- OpenAI official API:     https://api.openai.com/v1/chat/completions
- Anthropic official API:  https://api.anthropic.com/v1/messages
- Google Gemini API:       https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent
- Local Ollama:            http://127.0.0.1:11434/api/chat  (100% offline)
"""

from __future__ import annotations

import base64
import json
import mimetypes
import re
import uuid
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote, urlparse

import httpx

from . import notes_tools, storage, uploads, web_tools
from .config import (
    GENERATED_DIR,
    VIDEOS_DIR,
    build_system_prompt,
    get_api_key,
    load_settings,
    resolve_chat_provider,
)

MAX_TOOL_ROUNDS = 6


class ProviderError(RuntimeError):
    """User-facing error returned gracefully to the MoodyAI chat UI."""


def _is_loopback_url(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return host in ("127.0.0.1", "localhost", "::1")


def _openai_tools() -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": spec["name"],
                "description": spec["description"],
                "parameters": spec["parameters"],
            },
        }
        for spec in notes_tools.TOOL_SPECS
    ]


def _anthropic_tools() -> list[dict[str, Any]]:
    return [
        {
            "name": spec["name"],
            "description": spec["description"],
            "input_schema": spec["parameters"],
        }
        for spec in notes_tools.TOOL_SPECS
    ]


def _safe_image_ext(mime_type: str) -> str:
    ext = mimetypes.guess_extension(mime_type or "image/png") or ".png"
    if ext == ".jpe":
        ext = ".jpg"
    if ext not in (".png", ".jpg", ".jpeg", ".webp"):
        return ".png"
    return ext


def _slug_short(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return s[:36] or "image"


def _gemini_tools() -> list[dict[str, Any]]:
    decls: list[dict[str, Any]] = []
    for spec in notes_tools.TOOL_SPECS:
        entry: dict[str, Any] = {
            "name": spec["name"],
            "description": spec["description"],
        }
        params = spec.get("parameters") or {}
        if params.get("properties"):
            entry["parameters"] = params
        decls.append(entry)
    return [{"functionDeclarations": decls}]


def _compose_text_with_files(msg: dict[str, Any]) -> str:
    """Append extracted reference text/PDF contents to a user message cleanly."""
    base = str(msg.get("content") or "")
    attachments = msg.get("attachments") or []
    file_blocks: list[str] = []
    for att in attachments:
        if att.get("kind") in ("text", "pdf") and att.get("extracted_text"):
            fname = att.get("original_name") or att.get("filename") or "file"
            file_blocks.append(f"--- Attached reference file: {fname} ---\n{att['extracted_text']}\n--- End of {fname} ---")
    if not file_blocks:
        return base
    return (base + "\n\n" if base.strip() else "") + "\n\n".join(file_blocks)


def _image_attachments(msg: dict[str, Any]) -> list[tuple[str, str]]:
    """Return list of (base64_data, mime_type) for image attachments on a message."""
    out: list[tuple[str, str]] = []
    for att in msg.get("attachments") or []:
        if att.get("kind") == "image" and att.get("filename"):
            try:
                out.append(uploads.load_image_base64(str(att["filename"])))
            except FileNotFoundError:
                continue
    return out


async def _generate_image_pollinations(
    prompt: str,
    aspect_ratio: str = "1:1",
    conversation_id: str | None = None,
) -> dict[str, Any]:
    """Free, key-less fallback image generator via Pollinations.ai."""
    ratio_dims = {
        "1:1": (1024, 1024),
        "16:9": (1280, 720),
        "9:16": (720, 1280),
        "4:3": (1024, 768),
        "3:4": (768, 1024),
    }
    w, h = ratio_dims.get(aspect_ratio, (1024, 1024))
    seed = uuid.uuid4().int % 2_000_000_000
    url = (
        f"https://image.pollinations.ai/prompt/{quote(prompt.strip())}"
        f"?width={w}&height={h}&nologo=true&seed={seed}"
    )
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
        resp = await client.get(url)
    if resp.status_code >= 400 or not (resp.headers.get("content-type") or "").startswith("image/"):
        raise ProviderError(f"Free image fallback error (HTTP {resp.status_code}). Please try again in a moment.")

    mime_type = (resp.headers.get("content-type") or "image/jpeg").split(";")[0].strip()
    ext = _safe_image_ext(mime_type)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"{stamp}-{_slug_short(prompt)}-{uuid.uuid4().hex[:6]}{ext}"
    out_path = (GENERATED_DIR / filename).resolve()
    if not out_path.is_relative_to(GENERATED_DIR.resolve()):
        raise ProviderError("Invalid output path for generated image.")
    out_path.write_bytes(resp.content)

    return storage.record_generated_image(
        filename=filename,
        prompt=prompt.strip(),
        aspect_ratio=aspect_ratio if aspect_ratio in ratio_dims else "1:1",
        model="pollinations-free",
        conversation_id=conversation_id,
    )


async def generate_image_gemini(
    prompt: str,
    aspect_ratio: str = "1:1",
    conversation_id: str | None = None,
    reference_filename: str | None = None,
) -> dict[str, Any]:
    """Generate (or edit with a reference image) using Gemini API, falling back free to Pollinations."""
    settings = load_settings()
    if settings.get("strict_offline"):
        raise ProviderError(
            "Strict Offline Mode is turned on, so MoodyAI blocked image generation. "
            "Turn off Strict Offline Mode in Settings to generate images."
        )

    api_key = get_api_key("GEMINI_API_KEY")
    if not api_key:
        if reference_filename:
            raise ProviderError("Reference-image editing requires a Gemini API key with billing enabled.")
        return await _generate_image_pollinations(prompt, aspect_ratio, conversation_id)

    model = (settings.get("gemini_image_model") or "gemini-3.1-flash-image").strip()
    if not re.match(r"^[a-zA-Z0-9._-]+$", model):
        raise ProviderError("Invalid Gemini image model ID.")

    allowed_ratios = {"1:1", "16:9", "9:16", "4:3", "3:4"}
    ratio = aspect_ratio if aspect_ratio in allowed_ratios else "1:1"

    parts_in: list[dict[str, Any]] = []
    if reference_filename:
        try:
            ref_b64, ref_mime = uploads.load_image_base64(reference_filename)
            parts_in.append({
                "inlineData": {
                    "mimeType": ref_mime,
                    "data": ref_b64,
                }
            })
        except FileNotFoundError as exc:
            raise ProviderError("Reference image was not found.") from exc
    parts_in.append({"text": prompt.strip()})

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": parts_in,
            }
        ],
        "generationConfig": {
            "responseModalities": ["TEXT", "IMAGE"],
            "imageConfig": {
                "aspectRatio": ratio,
            },
        },
    }

    async with httpx.AsyncClient(timeout=90.0) as client:
        resp = await client.post(
            url,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
            json=payload,
        )

    if resp.status_code >= 400:
        detail = _extract_api_error(resp)
        # Fallback retry without imageConfig if an older model rejects it
        if resp.status_code == 400 and "imageConfig" in detail:
            payload["generationConfig"].pop("imageConfig", None)
            async with httpx.AsyncClient(timeout=90.0) as client:
                resp = await client.post(
                    url,
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": api_key,
                    },
                    json=payload,
                )
        if resp.status_code >= 400:
            # Automatically fall back to free, keyless Pollinations image generation on 429/404!
            if resp.status_code in (429, 404, 503) and not reference_filename:
                return await _generate_image_pollinations(prompt, ratio, conversation_id)
            err_msg = _extract_api_error(resp)
            if resp.status_code == 429:
                raise ProviderError(
                    "Google AI Studio's free tier does not include reference-image editing quota "
                    f"for `{model}` (HTTP 429). Try generating without a reference image to use the free fallback."
                )
            raise ProviderError(f"Gemini API error ({resp.status_code}): {err_msg}")

    data = resp.json()
    candidates = data.get("candidates") or []
    image_b64: str | None = None
    mime_type = "image/png"
    caption_parts: list[str] = []

    for cand in candidates:
        parts = ((cand.get("content") or {}).get("parts")) or []
        for part in parts:
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data") and not image_b64:
                image_b64 = inline["data"]
                mime_type = inline.get("mimeType") or inline.get("mime_type") or "image/png"
            elif part.get("text"):
                caption_parts.append(str(part["text"]).strip())

    if not image_b64:
        raise ProviderError(
            "Gemini returned a response without an image. Try a clearer visual prompt or "
            "switch the image model in Settings (e.g., gemini-3.1-flash-image or gemini-2.5-flash-image)."
        )

    raw_bytes = base64.b64decode(image_b64)
    ext = _safe_image_ext(mime_type)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"{stamp}-{_slug_short(prompt)}-{uuid.uuid4().hex[:6]}{ext}"
    out_path = (GENERATED_DIR / filename).resolve()
    if not out_path.is_relative_to(GENERATED_DIR.resolve()):
        raise ProviderError("Invalid output path for generated image.")
    out_path.write_bytes(raw_bytes)

    record = storage.record_generated_image(
        filename=filename,
        prompt=prompt.strip(),
        aspect_ratio=ratio,
        model=model,
        conversation_id=conversation_id,
    )
    if caption_parts:
        record["caption"] = "\n".join(caption_parts)
    return record


def _safe_higgsfield_model_path(model_path: str) -> str:
    cleaned = model_path.strip().strip("/")
    if not cleaned or not re.match(r"^[a-zA-Z0-9._/-]+$", cleaned) or ".." in cleaned:
        raise ProviderError("Invalid Higgsfield model path.")
    return cleaned


async def _submit_video_fal(
    prompt: str,
    aspect_ratio: str = "16:9",
    duration: int = 5,
    resolution: str = "720p",
    conversation_id: str | None = None,
) -> dict[str, Any]:
    """Submit an async text-to-video job via Fal.ai official queue API (free credits on signup, no card)."""
    settings = load_settings()
    api_key = get_api_key("FAL_KEY")
    model_path = _safe_higgsfield_model_path(
        settings.get("fal_video_model") or "fal-ai/wan/v2.2-a14b/text-to-video"
    )
    allowed_ratios = {"16:9", "9:16", "1:1", "4:3", "3:4"}
    ratio = aspect_ratio if aspect_ratio in allowed_ratios else "16:9"
    dur = max(2, min(15, int(duration or 5)))
    res = resolution if resolution in ("480p", "720p", "1080p") else "720p"

    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(
            f"https://queue.fal.run/{model_path}",
            headers={"Authorization": f"Key {api_key}", "Content-Type": "application/json"},
            json={"prompt": prompt.strip(), "aspect_ratio": ratio, "resolution": res},
        )
    if resp.status_code >= 400:
        raise ProviderError(f"Fal.ai API error ({resp.status_code}): {_extract_api_error(resp)}")

    data = resp.json()
    request_id = data.get("request_id")
    status_url = data.get("status_url") or data.get("response_url")
    cancel_url = data.get("cancel_url")
    return storage.create_video_job(
        request_id=str(request_id) if request_id else None,
        status_url=str(status_url) if status_url else None,
        cancel_url=str(cancel_url) if cancel_url else None,
        prompt=prompt.strip(),
        aspect_ratio=ratio,
        duration=dur,
        resolution=res,
        model=f"fal:{model_path}",
        status=str(data.get("status") or "queued").lower(),
        conversation_id=conversation_id,
    )


async def submit_video_higgsfield(
    prompt: str,
    aspect_ratio: str = "16:9",
    duration: int = 5,
    resolution: str = "720p",
    conversation_id: str | None = None,
) -> dict[str, Any]:
    """Submit an async text-to-video job (Higgsfield primary, Fal.ai free-credit fallback)."""
    settings = load_settings()
    if settings.get("strict_offline"):
        raise ProviderError(
            "Strict Offline Mode is turned on, so MoodyAI blocked the outbound video request. "
            "Turn off Strict Offline Mode in Settings to generate videos."
        )

    api_key = get_api_key("HIGGSFIELD_API_KEY")
    if not api_key:
        if get_api_key("FAL_KEY"):
            return await _submit_video_fal(prompt, aspect_ratio, duration, resolution, conversation_id)
        raise ProviderError(
            "No video API key is set yet. Full MP4 motion video needs a free-credit Fal.ai key "
            "(no credit card: https://fal.ai/dashboard/keys) OR a Higgsfield API key in Settings. "
            "A free preview frame can be generated right away with `generate_image`!"
        )

    model_path = _safe_higgsfield_model_path(
        settings.get("higgsfield_video_model") or "bytedance/seedance-2.0/text-to-video"
    )
    allowed_ratios = {"16:9", "9:16", "1:1", "4:3", "3:4"}
    ratio = aspect_ratio if aspect_ratio in allowed_ratios else "16:9"
    dur = max(2, min(15, int(duration or 5)))
    res = resolution if resolution in ("480p", "720p", "1080p") else "720p"

    url = f"https://api.higgsfield.ai/{model_path}"
    payload = {
        "prompt": prompt.strip(),
        "aspect_ratio": ratio,
        "duration": dur,
        "resolution": res,
    }

    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(
            url,
            headers={
                "Authorization": f"Key {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )

    if resp.status_code >= 400:
        raise ProviderError(f"Higgsfield API error ({resp.status_code}): {_extract_api_error(resp)}")

    data = resp.json()
    request_id = data.get("request_id") or data.get("id")
    status_url = data.get("status_url") or (
        f"https://api.higgsfield.ai/requests/{request_id}/status" if request_id else None
    )
    cancel_url = data.get("cancel_url") or (
        f"https://api.higgsfield.ai/requests/{request_id}/cancel" if request_id else None
    )
    remote_status = str(data.get("status") or "queued").lower()

    # Handle unexpected immediate completion
    video_obj = data.get("video") if isinstance(data.get("video"), dict) else {}
    remote_video_url = video_obj.get("url") or (data.get("output_url") if isinstance(data.get("output_url"), str) else None)
    filename: str | None = None
    if remote_video_url and remote_status == "completed":
        filename = await _download_video_locally(remote_video_url, prompt)

    return storage.create_video_job(
        request_id=str(request_id) if request_id else None,
        status_url=str(status_url) if status_url else None,
        cancel_url=str(cancel_url) if cancel_url else None,
        prompt=prompt.strip(),
        aspect_ratio=ratio,
        duration=dur,
        resolution=res,
        model=model_path,
        status=remote_status,
        filename=filename,
        remote_url=remote_video_url,
        conversation_id=conversation_id,
    )


async def _download_video_locally(remote_url: str, prompt: str) -> str:
    parsed = urlparse(remote_url)
    if parsed.scheme not in ("https", "http"):
        raise ProviderError("Refused non-HTTP video download URL.")
    async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
        resp = await client.get(remote_url)
    if resp.status_code >= 400:
        raise ProviderError(f"Could not download completed video ({resp.status_code}).")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"{stamp}-{_slug_short(prompt)}-{uuid.uuid4().hex[:6]}.mp4"
    out_path = (VIDEOS_DIR / filename).resolve()
    if not out_path.is_relative_to(VIDEOS_DIR.resolve()):
        raise ProviderError("Invalid local output path for generated video.")
    out_path.write_bytes(resp.content)
    return filename


async def poll_video_higgsfield(video_id: str) -> dict[str, Any]:
    """Check Higgsfield status for a job and download the MP4 locally once ready."""
    job = storage.get_video_job(video_id)
    if not job:
        raise ProviderError("Video job not found.")
    if job["status"] in ("completed", "failed", "cancelled") and (job.get("filename") or job["status"] != "completed"):
        return job

    settings = load_settings()
    if settings.get("strict_offline"):
        return job

    is_fal = str(job.get("model") or "").startswith("fal:")
    api_key = get_api_key("FAL_KEY") if is_fal else get_api_key("HIGGSFIELD_API_KEY")
    if not api_key:
        raise ProviderError("No video API key configured to check video status.")

    status_url = job.get("status_url")
    if not status_url and job.get("request_id") and not is_fal:
        status_url = f"https://api.higgsfield.ai/requests/{job['request_id']}/status"
    if not status_url:
        raise ProviderError("Video job is missing a status URL.")

    parsed_status = urlparse(status_url)
    host = (parsed_status.hostname or "").lower()
    allowed_host = (
        host == "fal.run" or host.endswith(".fal.run")
        if is_fal
        else host == "higgsfield.ai" or host.endswith(".higgsfield.ai")
    )
    if parsed_status.scheme != "https" or not allowed_host:
        raise ProviderError("Refused unexpected status URL host.")

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(status_url, headers={"Authorization": f"Key {api_key}"})
        if resp.status_code >= 400:
            raise ProviderError(f"Video status error ({resp.status_code}): {_extract_api_error(resp)}")
        data = resp.json()
        remote_status = str(data.get("status") or job["status"]).lower()
        # Fal.ai returns COMPLETED status and places output under response_url
        if is_fal and remote_status == "completed" and data.get("response_url"):
            resp_out = await client.get(str(data["response_url"]), headers={"Authorization": f"Key {api_key}"})
            if resp_out.status_code == 200:
                data = {**data, **resp_out.json()}
    err_msg = data.get("error")
    if isinstance(err_msg, dict):
        err_msg = err_msg.get("message") or str(err_msg)

    video_obj = data.get("video") if isinstance(data.get("video"), dict) else {}
    remote_video_url = video_obj.get("url") or job.get("remote_url")

    filename = job.get("filename")
    if remote_status == "completed" and remote_video_url and not filename:
        filename = await _download_video_locally(remote_video_url, job["prompt"])

    updated = storage.update_video_job(
        video_id,
        status=remote_status,
        filename=filename,
        remote_url=remote_video_url,
        error=str(err_msg) if err_msg else None,
    )
    return updated or job


async def execute_tool(
    name: str,
    arguments: dict[str, Any],
    conversation_id: str | None,
    tool_events: list[dict[str, Any]],
    generated_images: list[dict[str, Any]],
    generated_videos: list[dict[str, Any]],
    user_id: str | None = None,
) -> str:
    """Execute one MoodyAI tool and record a UI-friendly activity chip."""
    try:
        if name == "list_notes":
            notes = notes_tools.list_notes(user_id=user_id)
            tool_events.append({
                "tool": name,
                "label": f"Listed {len(notes)} note{'s' if len(notes) != 1 else ''}",
                "status": "ok",
            })
            return json.dumps({"notes": notes}, ensure_ascii=False)

        if name == "create_note":
            note = notes_tools.create_note(
                title=str(arguments.get("title", "Untitled Note")),
                content=str(arguments.get("content", "")),
                tags=arguments.get("tags") if isinstance(arguments.get("tags"), list) else None,
                user_id=user_id,
            )
            tool_events.append({
                "tool": name,
                "label": f"Created note: {note['title']}",
                "filename": note["filename"],
                "status": "ok",
            })
            return json.dumps(note, ensure_ascii=False)

        if name == "read_note":
            note = notes_tools.read_note(str(arguments.get("name_or_title", "")), user_id=user_id)
            tool_events.append({
                "tool": name,
                "label": f"Read note: {note['title']}",
                "filename": note["filename"],
                "status": "ok",
            })
            return json.dumps(note, ensure_ascii=False)

        if name == "update_note":
            mode = str(arguments.get("mode", "replace"))
            if mode not in ("replace", "append"):
                mode = "replace"
            note = notes_tools.update_note(
                name_or_title=str(arguments.get("name_or_title", "")),
                content=str(arguments.get("content", "")),
                mode=mode,
                user_id=user_id,
            )
            action = "Appended to" if mode == "append" else "Updated"
            tool_events.append({
                "tool": name,
                "label": f"{action} note: {note['title']}",
                "filename": note["filename"],
                "status": "ok",
            })
            return json.dumps(note, ensure_ascii=False)

        if name == "search_notes":
            query = str(arguments.get("query", ""))
            matches = notes_tools.search_notes(query, user_id=user_id)
            tool_events.append({
                "tool": name,
                "label": f"Searched notes for \"{query}\" ({len(matches)} match{'es' if len(matches) != 1 else ''})",
                "status": "ok",
            })
            return json.dumps({"query": query, "matches": matches}, ensure_ascii=False)

        if name == "delete_note":
            res = notes_tools.delete_note(str(arguments.get("name_or_title", "")), user_id=user_id)
            tool_events.append({
                "tool": name,
                "label": f"Deleted note: {res['filename']}",
                "status": "ok",
            })
            return json.dumps(res, ensure_ascii=False)

        if name == "generate_image":
            prompt = str(arguments.get("prompt", "")).strip()
            aspect_ratio = str(arguments.get("aspect_ratio", "1:1"))
            if not prompt:
                raise ValueError("Image prompt cannot be empty.")
            record = await generate_image_gemini(
                prompt=prompt,
                aspect_ratio=aspect_ratio,
                conversation_id=conversation_id,
            )
            generated_images.append(record)
            used_engine = "Free Pollinations" if record.get("model") == "pollinations-free" else "Gemini API"
            tool_events.append({
                "tool": name,
                "label": f"Generated image via {used_engine}",
                "image_url": record["url"],
                "status": "ok",
            })
            return json.dumps(
                {
                    "status": "generated",
                    "filename": record["filename"],
                    "url": record["url"],
                    "prompt": record["prompt"],
                    "aspect_ratio": record["aspect_ratio"],
                },
                ensure_ascii=False,
            )

        if name == "generate_video":
            prompt = str(arguments.get("prompt", "")).strip()
            aspect_ratio = str(arguments.get("aspect_ratio", "16:9"))
            raw_dur = arguments.get("duration", 5)
            dur_match = re.search(r"\d+", str(raw_dur))
            duration = int(dur_match.group(0)) if dur_match else 5
            resolution = str(arguments.get("resolution", "720p"))
            if not prompt:
                raise ValueError("Video prompt cannot be empty.")
            record = await submit_video_higgsfield(
                prompt=prompt,
                aspect_ratio=aspect_ratio,
                duration=duration,
                resolution=resolution,
                conversation_id=conversation_id,
            )
            generated_videos.append(record)
            tool_events.append({
                "tool": name,
                "label": f"Video job {record['status']} (Higgsfield API)",
                "video_id": record["id"],
                "status": "ok",
            })
            return json.dumps(
                {
                    "status": record["status"],
                    "video_id": record["id"],
                    "request_id": record["request_id"],
                    "prompt": record["prompt"],
                    "duration": record["duration"],
                    "aspect_ratio": record["aspect_ratio"],
                    "note": "The UI is polling status automatically and will display the video once complete.",
                },
                ensure_ascii=False,
            )

        if name == "web_search":
            query = str(arguments.get("query", "")).strip()
            max_results = int(arguments.get("max_results", 6) or 6)
            res = await web_tools.web_search(query, max_results=max_results)
            tool_events.append({
                "tool": name,
                "label": f"Searched web: \"{query}\" ({len(res['results'])} results)",
                "status": "ok",
            })
            return json.dumps(res, ensure_ascii=False)

        if name == "fetch_webpage":
            url = str(arguments.get("url", "")).strip()
            res = await web_tools.fetch_webpage(url)
            tool_events.append({
                "tool": name,
                "label": f"Read webpage: {urlparse(res['url']).hostname or url}",
                "status": "ok",
            })
            return json.dumps(res, ensure_ascii=False)

        if name == "summarize_chat_to_file":
            title = str(arguments.get("title") or "Chat Summary").strip()
            summary = str(arguments.get("summary") or "").strip()
            raw_tags = arguments.get("tags")
            tags = [str(t) for t in raw_tags] if isinstance(raw_tags, list) and raw_tags else ["summary", "chat"]
            note = notes_tools.create_note(title=title, content=summary, tags=tags, user_id=user_id)
            tool_events.append({
                "tool": name,
                "label": f"Saved summary file: {note['filename']}",
                "filename": note["filename"],
                "status": "ok",
            })
            return json.dumps(
                {
                    "status": "saved",
                    "filename": note["filename"],
                    "title": note["title"],
                    "download_url": f"/api/notes/{note['filename']}/download",
                },
                ensure_ascii=False,
            )

        tool_events.append({"tool": name, "label": f"Unknown tool: {name}", "status": "error"})
        return json.dumps({"error": f"Unknown tool '{name}'."})

    except Exception as exc:
        tool_events.append({"tool": name, "label": f"{name} failed", "detail": str(exc), "status": "error"})
        return json.dumps({"error": str(exc)}, ensure_ascii=False)


def _extract_api_error(resp: httpx.Response) -> str:
    try:
        data = resp.json()
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                return str(err.get("message") or err)
            if isinstance(err, str):
                return err
            if data.get("message"):
                return str(data["message"])
    except Exception:
        pass
    return resp.text[:300] or f"HTTP {resp.status_code}"


async def list_ollama_models(base_url: str | None = None) -> dict[str, Any]:
    settings = load_settings()
    url = (base_url or settings.get("ollama_base_url") or "http://127.0.0.1:11434").rstrip("/")
    if settings.get("strict_offline") and not _is_loopback_url(url):
        return {"available": False, "models": [], "error": "Strict Offline Mode only allows local Ollama URLs."}
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(f"{url}/api/tags")
        if resp.status_code >= 400:
            return {"available": False, "models": [], "error": f"HTTP {resp.status_code}"}
        data = resp.json()
        models = [m.get("name") for m in data.get("models", []) if m.get("name")]
        return {"available": True, "models": models, "error": None}
    except Exception as exc:
        return {"available": False, "models": [], "error": str(exc)}


def _clean_history(history: list[dict[str, Any]], merge_adjacent: bool = False) -> list[dict[str, Any]]:
    """Strip local setup notices, preserve attachments, and optionally merge adjacent same-role turns."""
    cleaned: list[dict[str, Any]] = []
    for msg in history:
        if msg.get("provider") == "system":
            continue
        role = msg.get("role") if msg.get("role") in ("user", "assistant") else "user"
        text = _compose_text_with_files(msg)
        atts = msg.get("attachments") or []
        if not text.strip() and not atts:
            continue
        if merge_adjacent and cleaned and cleaned[-1]["role"] == role:
            cleaned[-1]["content"] = (cleaned[-1]["content"] + "\n\n" + text).strip()
            cleaned[-1]["attachments"] = [*cleaned[-1]["attachments"], *atts]
        else:
            cleaned.append({"role": role, "content": text, "attachments": list(atts)})
    if merge_adjacent:
        while cleaned and cleaned[0]["role"] != "user":
            cleaned.pop(0)
    return cleaned


def _format_openai_messages(history: list[dict[str, Any]], system_prompt: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    for msg in _clean_history(history):
        imgs = _image_attachments(msg) if msg["role"] == "user" else []
        if imgs:
            content_parts: list[dict[str, Any]] = []
            if msg["content"].strip():
                content_parts.append({"type": "text", "text": msg["content"]})
            for b64, mime in imgs:
                content_parts.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime};base64,{b64}"},
                })
            out.append({"role": msg["role"], "content": content_parts})
        else:
            out.append({"role": msg["role"], "content": msg["content"]})
    return out


def _format_anthropic_messages(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for msg in _clean_history(history, merge_adjacent=True):
        imgs = _image_attachments(msg) if msg["role"] == "user" else []
        if imgs:
            blocks: list[dict[str, Any]] = []
            for b64, mime in imgs:
                blocks.append({
                    "type": "image",
                    "source": {"type": "base64", "media_type": mime, "data": b64},
                })
            if msg["content"].strip():
                blocks.append({"type": "text", "text": msg["content"]})
            out.append({"role": msg["role"], "content": blocks})
        else:
            out.append({"role": msg["role"], "content": msg["content"]})
    return out


def _format_ollama_messages(history: list[dict[str, Any]], system_prompt: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    for msg in _clean_history(history):
        entry: dict[str, Any] = {"role": msg["role"], "content": msg["content"]}
        if msg["role"] == "user":
            imgs = [b64 for b64, _ in _image_attachments(msg)]
            if imgs:
                entry["images"] = imgs
        out.append(entry)
    return out


async def _run_openai_compat(
    provider_name: str,
    endpoint_url: str,
    api_key: str,
    model: str,
    history: list[dict[str, Any]],
    system_prompt: str,
    settings: dict[str, Any],
    conversation_id: str | None,
    extra_headers: dict[str, str] | None = None,
    user_id: str | None = None,
) -> dict[str, Any]:
    messages: list[dict[str, Any]] = _format_openai_messages(history, system_prompt)
    tool_events: list[dict[str, Any]] = []
    generated_images: list[dict[str, Any]] = []
    generated_videos: list[dict[str, Any]] = []
    use_temp = True
    use_tools = True

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        **(extra_headers or {}),
    }

    async with httpx.AsyncClient(timeout=90.0) as client:
        for _ in range(MAX_TOOL_ROUNDS):
            payload: dict[str, Any] = {
                "model": model,
                "messages": messages,
            }
            if use_tools:
                payload["tools"] = _openai_tools()
                payload["tool_choice"] = "auto"
            if use_temp:
                payload["temperature"] = float(settings.get("temperature", 0.7))

            resp = await client.post(endpoint_url, headers=headers, json=payload)

            if resp.status_code == 400 and use_temp and "temperature" in resp.text.lower():
                use_temp = False
                payload.pop("temperature", None)
                resp = await client.post(endpoint_url, headers=headers, json=payload)

            if resp.status_code in (400, 404) and use_tools and "tool" in resp.text.lower():
                use_tools = False
                payload.pop("tools", None)
                payload.pop("tool_choice", None)
                resp = await client.post(endpoint_url, headers=headers, json=payload)

            if resp.status_code >= 400:
                raise ProviderError(f"{provider_name.title()} API error ({resp.status_code}): {_extract_api_error(resp)}")

            data = resp.json()
            choice_msg = data["choices"][0]["message"]
            tool_calls = choice_msg.get("tool_calls") or []

            if not tool_calls:
                return {
                    "content": (choice_msg.get("content") or "").strip(),
                    "provider": provider_name,
                    "model": data.get("model") or model,
                    "tool_events": tool_events,
                    "images": generated_images,
                    "videos": generated_videos,
                }

            messages.append({
                "role": "assistant",
                "content": choice_msg.get("content") or "",
                "tool_calls": tool_calls,
            })

            for call in tool_calls:
                fn = call.get("function") or {}
                fn_name = str(fn.get("name", ""))
                raw_args = fn.get("arguments") or "{}"
                try:
                    args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                except json.JSONDecodeError:
                    args = {}
                result_str = await execute_tool(
                    fn_name, args, conversation_id, tool_events, generated_images, generated_videos, user_id=user_id
                )
                messages.append({
                    "role": "tool",
                    "tool_call_id": call.get("id", ""),
                    "content": result_str,
                })

    return {
        "content": "I completed several steps, though I hit my tool step limit before wrapping up. Let me know if you'd like me to continue!",
        "provider": provider_name,
        "model": model,
        "tool_events": tool_events,
        "images": generated_images,
        "videos": generated_videos,
    }


async def _run_openai(
    history: list[dict[str, Any]],
    system_prompt: str,
    settings: dict[str, Any],
    conversation_id: str | None,
    user_id: str | None = None,
) -> dict[str, Any]:
    api_key = get_api_key("OPENAI_API_KEY")
    if not api_key:
        raise ProviderError(
            "OpenAI API key is not set yet. Open **Settings** (bottom-left) to add your "
            "official OpenAI key, or switch to **Local Ollama** / **OpenRouter** / **Gemini**."
        )
    model = (settings.get("openai_model") or "gpt-6.2-sol").strip()
    return await _run_openai_compat(
        "openai",
        "https://api.openai.com/v1/chat/completions",
        api_key,
        model,
        history,
        system_prompt,
        settings,
        conversation_id,
        user_id=user_id,
    )


async def _run_openrouter(
    history: list[dict[str, Any]],
    system_prompt: str,
    settings: dict[str, Any],
    conversation_id: str | None,
    user_id: str | None = None,
) -> dict[str, Any]:
    api_key = get_api_key("OPENROUTER_API_KEY")
    if not api_key:
        raise ProviderError(
            "OpenRouter API key is not set yet. Grab a free key at https://openrouter.ai/keys "
            "and paste it in **Settings** to use `openrouter/free` and top open-weight models!"
        )
    model = (settings.get("openrouter_model") or "openrouter/free").strip()
    return await _run_openai_compat(
        "openrouter",
        "https://openrouter.ai/api/v1/chat/completions",
        api_key,
        model,
        history,
        system_prompt,
        settings,
        conversation_id,
        extra_headers={"X-Title": settings.get("assistant_name", "MoodyAI")},
        user_id=user_id,
    )


async def _run_groq(
    history: list[dict[str, Any]],
    system_prompt: str,
    settings: dict[str, Any],
    conversation_id: str | None,
    user_id: str | None = None,
) -> dict[str, Any]:
    api_key = get_api_key("GROQ_API_KEY")
    if not api_key:
        raise ProviderError(
            "Groq API key is not set yet. Grab a free key at https://console.groq.com/keys "
            "and paste it in **Settings** for ultra-fast replies!"
        )
    model = (settings.get("groq_model") or "llama-3.3-70b-versatile").strip()
    return await _run_openai_compat(
        "groq",
        "https://api.groq.com/openai/v1/chat/completions",
        api_key,
        model,
        history,
        system_prompt,
        settings,
        conversation_id,
        user_id=user_id,
    )


async def _run_anthropic(
    history: list[dict[str, Any]],
    system_prompt: str,
    settings: dict[str, Any],
    conversation_id: str | None,
    user_id: str | None = None,
) -> dict[str, Any]:
    api_key = get_api_key("ANTHROPIC_API_KEY")
    if not api_key:
        raise ProviderError(
            "Anthropic API key is not set yet. Open **Settings** (bottom-left) to add your "
            "official Anthropic key, or switch to **Local Ollama** to run offline."
        )

    model = (settings.get("anthropic_model") or "claude-sonnet-5-6").strip()
    messages: list[dict[str, Any]] = _format_anthropic_messages(history)

    tool_events: list[dict[str, Any]] = []
    generated_images: list[dict[str, Any]] = []
    generated_videos: list[dict[str, Any]] = []

    async with httpx.AsyncClient(timeout=90.0) as client:
        for _ in range(MAX_TOOL_ROUNDS):
            payload: dict[str, Any] = {
                "model": model,
                "max_tokens": 2048,
                "system": system_prompt,
                "messages": messages,
                "tools": _anthropic_tools(),
                "temperature": float(settings.get("temperature", 0.7)),
            }

            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json=payload,
            )

            if resp.status_code >= 400:
                raise ProviderError(f"Anthropic API error ({resp.status_code}): {_extract_api_error(resp)}")

            data = resp.json()
            blocks = data.get("content") or []
            tool_uses = [b for b in blocks if b.get("type") == "tool_use"]
            text_parts = [str(b.get("text", "")) for b in blocks if b.get("type") == "text"]

            if not tool_uses:
                return {
                    "content": "\n".join(text_parts).strip(),
                    "provider": "anthropic",
                    "model": data.get("model") or model,
                    "tool_events": tool_events,
                    "images": generated_images,
                    "videos": generated_videos,
                }

            messages.append({"role": "assistant", "content": blocks})
            tool_results: list[dict[str, Any]] = []
            for block in tool_uses:
                fn_name = str(block.get("name", ""))
                args = block.get("input") if isinstance(block.get("input"), dict) else {}
                result_str = await execute_tool(fn_name, args, conversation_id, tool_events, generated_images, generated_videos, user_id=user_id)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.get("id", ""),
                    "content": result_str,
                })
            messages.append({"role": "user", "content": tool_results})

    return {
        "content": "I completed several steps and paused at the tool step limit. Feel free to ask me to keep going!",
        "provider": "anthropic",
        "model": model,
        "tool_events": tool_events,
        "images": generated_images,
        "videos": generated_videos,
    }


async def _pick_ollama_model(base_url: str, preferred: str, needs_vision: bool) -> str:
    """Auto-route image turns to an installed local vision model (e.g. moondream/llava/qwen2.5vl)."""
    info = await list_ollama_models(base_url)
    installed = info.get("models") or []
    if not installed:
        return preferred
    vision_hints = ("moondream", "llava", "vision", "vl", "minicpm-v", "gemma3")
    if needs_vision:
        for m in installed:
            if any(h in m.lower() for h in vision_hints):
                return m
    if preferred in installed:
        return preferred
    return installed[0]


async def _run_ollama(
    history: list[dict[str, Any]],
    system_prompt: str,
    settings: dict[str, Any],
    conversation_id: str | None,
    user_id: str | None = None,
) -> dict[str, Any]:
    base_url = (settings.get("ollama_base_url") or "http://127.0.0.1:11434").rstrip("/")
    if settings.get("strict_offline") and not _is_loopback_url(base_url):
        raise ProviderError(
            "Strict Offline Mode only allows connections to local loopback addresses "
            "(127.0.0.1 / localhost)."
        )

    preferred_model = (settings.get("ollama_model") or "qwen2.5:1.5b").strip()
    has_images = any(
        bool(_image_attachments(m))
        for m in history
        if m.get("role") == "user"
    )
    model = await _pick_ollama_model(base_url, preferred_model, has_images)
    messages: list[dict[str, Any]] = _format_ollama_messages(history, system_prompt)

    tool_events: list[dict[str, Any]] = []
    generated_images: list[dict[str, Any]] = []
    generated_videos: list[dict[str, Any]] = []
    include_tools = True

    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            for _ in range(MAX_TOOL_ROUNDS):
                payload: dict[str, Any] = {
                    "model": model,
                    "messages": messages,
                    "stream": False,
                    "options": {"temperature": float(settings.get("temperature", 0.7))},
                }
                if include_tools:
                    payload["tools"] = _openai_tools()

                resp = await client.post(f"{base_url}/api/chat", json=payload)

                # If a local model doesn't support native tool calling, retry smoothly without tools
                if resp.status_code == 400 and include_tools and "tool" in resp.text.lower():
                    include_tools = False
                    payload.pop("tools", None)
                    resp = await client.post(f"{base_url}/api/chat", json=payload)

                if resp.status_code >= 400:
                    raise ProviderError(f"Ollama error ({resp.status_code}): {_extract_api_error(resp)}")

                data = resp.json()
                message = data.get("message") or {}
                tool_calls = message.get("tool_calls") or []

                if not tool_calls:
                    return {
                        "content": (message.get("content") or "").strip(),
                        "provider": "ollama",
                        "model": data.get("model") or model,
                        "tool_events": tool_events,
                        "images": generated_images,
                        "videos": generated_videos,
                    }

                messages.append(message)
                for call in tool_calls:
                    fn = call.get("function") or {}
                    fn_name = str(fn.get("name", ""))
                    raw_args = fn.get("arguments") or {}
                    if isinstance(raw_args, str):
                        try:
                            args = json.loads(raw_args)
                        except json.JSONDecodeError:
                            args = {}
                    else:
                        args = dict(raw_args)
                    result_str = await execute_tool(fn_name, args, conversation_id, tool_events, generated_images, generated_videos, user_id=user_id)
                    messages.append({"role": "tool", "content": result_str})
    except httpx.ConnectError as exc:
        raise ProviderError(
            "MoodyAI isn't connected to an AI model yet! You have two legal, private options:\n\n"
            "1. **Run 100% locally & offline** — Install [Ollama](https://ollama.com), run "
            "`ollama run qwen2.5:3b` in a terminal, and MoodyAI will connect automatically with zero data leaving your PC.\n"
            "2. **Use official cloud APIs** — Open **Settings** (bottom-left) and add your own "
            "OpenAI, Anthropic, or Gemini API key. Your chat history and notes still stay strictly on your PC.\n\n"
            "Meanwhile, your **Notes** workspace works 100% locally right now!"
        ) from exc

    return {
        "content": "I paused after several local tool steps. Ask me if you'd like to continue!",
        "provider": "ollama",
        "model": model,
        "tool_events": tool_events,
        "images": generated_images,
        "videos": generated_videos,
    }


async def _run_gemini_chat(
    history: list[dict[str, Any]],
    system_prompt: str,
    settings: dict[str, Any],
    conversation_id: str | None,
    user_id: str | None = None,
) -> dict[str, Any]:
    api_key = get_api_key("GEMINI_API_KEY")
    if not api_key:
        raise ProviderError(
            "Gemini API key is not set yet. Open **Settings** to add a free-tier Google AI Studio "
            "key, or switch to **Local Ollama** to run offline."
        )

    primary_model = (settings.get("gemini_chat_model") or "gemini-3-flash-preview").strip()
    if not re.match(r"^[a-zA-Z0-9._-]+$", primary_model):
        raise ProviderError("Invalid Gemini chat model ID.")

    # Auto-failover if a Gemini model is temporarily overloaded (503/429/timeout)
    model_chain = [primary_model]
    for fb in ("gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-3.5-flash"):
        if fb not in model_chain:
            model_chain.append(fb)
    active_model = primary_model

    contents: list[dict[str, Any]] = []
    for msg in _clean_history(history, merge_adjacent=True):
        role = "model" if msg["role"] == "assistant" else "user"
        parts: list[dict[str, Any]] = []
        if role == "user":
            for b64, mime in _image_attachments(msg):
                parts.append({"inlineData": {"mimeType": mime, "data": b64}})
        if msg["content"].strip():
            parts.append({"text": msg["content"]})
        if parts:
            contents.append({"role": role, "parts": parts})

    tool_events: list[dict[str, Any]] = []
    generated_images: list[dict[str, Any]] = []
    generated_videos: list[dict[str, Any]] = []

    async with httpx.AsyncClient(timeout=45.0) as client:
        for _ in range(MAX_TOOL_ROUNDS):
            payload: dict[str, Any] = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": contents,
                "tools": _gemini_tools(),
                "generationConfig": {"temperature": float(settings.get("temperature", 0.7))},
            }
            resp = None
            last_err = ""
            for candidate_model in model_chain:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{candidate_model}:generateContent"
                try:
                    attempt = await client.post(
                        url,
                        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                        json=payload,
                    )
                except httpx.TimeoutException:
                    last_err = f"{candidate_model} timed out"
                    continue
                if attempt.status_code in (429, 500, 502, 503, 504):
                    last_err = f"{candidate_model} HTTP {attempt.status_code}: {_extract_api_error(attempt)}"
                    continue
                resp = attempt
                active_model = candidate_model
                break

            if resp is None:
                raise ProviderError(f"All Gemini models are temporarily busy: {last_err}")
            if resp.status_code >= 400:
                raise ProviderError(f"Gemini API error ({resp.status_code}): {_extract_api_error(resp)}")

            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                raise ProviderError("Gemini returned no candidates (possibly filtered).")
            model_content = candidates[0].get("content") or {}
            parts = model_content.get("parts") or []
            fn_calls = [p["functionCall"] for p in parts if p.get("functionCall")]
            text_parts = [str(p.get("text", "")) for p in parts if p.get("text")]

            if not fn_calls:
                return {
                    "content": "\n".join(text_parts).strip(),
                    "provider": "gemini",
                    "model": active_model,
                    "tool_events": tool_events,
                    "images": generated_images,
                    "videos": generated_videos,
                }

            contents.append({"role": "model", "parts": parts})
            response_parts: list[dict[str, Any]] = []
            for call in fn_calls:
                fn_name = str(call.get("name", ""))
                args = call.get("args") if isinstance(call.get("args"), dict) else {}
                result_str = await execute_tool(
                    fn_name, args, conversation_id, tool_events, generated_images, generated_videos, user_id=user_id
                )
                try:
                    parsed_result = json.loads(result_str)
                except json.JSONDecodeError:
                    parsed_result = {"result": result_str}
                response_parts.append({
                    "functionResponse": {
                        "name": fn_name,
                        "response": parsed_result,
                    }
                })
            contents.append({"role": "user", "parts": response_parts})

    return {
        "content": "I completed several steps and paused at the tool step limit. Ask me to keep going!",
        "provider": "gemini",
        "model": active_model,
        "tool_events": tool_events,
        "images": generated_images,
        "videos": generated_videos,
    }


async def run_chat(
    history: list[dict[str, Any]],
    conversation_id: str | None = None,
    conversation_mode: bool = False,
    user_id: str | None = None,
    action_mode: str | None = None,
) -> dict[str, Any]:
    """Dispatch a conversation turn to the active official API or local Ollama backend."""
    settings = load_settings()
    provider = resolve_chat_provider(settings)
    system_prompt = build_system_prompt(settings, conversation_mode=conversation_mode)
    mode_directives = {
        "search": "ACTIVE MODE: WEB SEARCH — The user enabled Web Search mode. Call `web_search` to look up accurate, up-to-date information for their message and cite sources clearly.",
        "note": "ACTIVE MODE: NOTE — The user enabled Note mode. Use `create_note` (or `update_note` if they ask to edit an existing note) to save their prompt as a clean local Markdown note.",
        "image": "ACTIVE MODE: IMAGE GENERATION — The user enabled Image mode. Call `generate_image` with a rich, detailed prompt based on what they asked for.",
        "video": "ACTIVE MODE: VIDEO GENERATION — The user enabled Video mode. Call `generate_video` with a cinematic prompt based on what they asked for.",
    }
    if action_mode in mode_directives:
        system_prompt += "\n\n" + mode_directives[action_mode]

    if provider == "openai":
        if settings.get("strict_offline"):
            raise ProviderError("Strict Offline Mode blocks OpenAI API calls.")
        return await _run_openai(history, system_prompt, settings, conversation_id, user_id=user_id)

    if provider == "anthropic":
        if settings.get("strict_offline"):
            raise ProviderError("Strict Offline Mode blocks Anthropic API calls.")
        return await _run_anthropic(history, system_prompt, settings, conversation_id, user_id=user_id)

    if provider == "openrouter":
        if settings.get("strict_offline"):
            raise ProviderError("Strict Offline Mode blocks OpenRouter API calls.")
        return await _run_openrouter(history, system_prompt, settings, conversation_id, user_id=user_id)

    if provider == "groq":
        if settings.get("strict_offline"):
            raise ProviderError("Strict Offline Mode blocks Groq API calls.")
        return await _run_groq(history, system_prompt, settings, conversation_id, user_id=user_id)

    if provider == "gemini":
        if settings.get("strict_offline"):
            raise ProviderError("Strict Offline Mode blocks Gemini API calls.")
        return await _run_gemini_chat(history, system_prompt, settings, conversation_id, user_id=user_id)

    return await _run_ollama(history, system_prompt, settings, conversation_id, user_id=user_id)


def build_local_fallback_summary(conv: dict[str, Any], messages: list[dict[str, Any]]) -> str:
    """Create a clean structured Markdown summary purely locally when no LLM is connected."""
    user_msgs = [m for m in messages if m.get("role") == "user"]
    asst_msgs = [m for m in messages if m.get("role") == "assistant" and m.get("provider") != "system"]
    lines = [
        f"## Overview",
        f"- **Conversation:** {conv.get('title', 'Untitled Chat')}",
        f"- **Mood:** {conv.get('mood', 'warm')}",
        f"- **Messages:** {len(messages)} total ({len(user_msgs)} from you, {len(asst_msgs)} from MoodyAI)",
        "",
        "## Key Topics & Messages",
    ]
    for m in messages:
        if m.get("provider") == "system":
            continue
        who = "You" if m["role"] == "user" else "MoodyAI"
        snippet = " ".join(str(m.get("content") or "").split())
        if len(snippet) > 180:
            snippet = snippet[:180] + "…"
        lines.append(f"- **{who}:** {snippet}")
    if any(m.get("attachments") for m in messages):
        names = [
            a.get("original_name") or a.get("filename", "file")
            for m in messages
            for a in (m.get("attachments") or [])
        ]
        lines.extend(["", "## Referenced Files", *[f"- `{n}`" for n in names]])
    return "\n".join(lines)


async def punctuate_transcript(text: str, lang: str | None = None) -> str:
    """Fast AI punctuation & capitalization polish for voice transcripts (never alters meaning)."""
    raw = (text or "").strip()
    if not raw or len(raw) < 3:
        return raw

    settings = load_settings()
    if settings.get("strict_offline"):
        return raw

    api_key = get_api_key("GEMINI_API_KEY")
    if not api_key:
        return raw

    lang_hint = f" (spoken language hint: {lang})" if lang and lang != "auto" else ""
    prompt = (
        "Add accurate capitalization, punctuation (periods, commas, question marks, exclamation marks, "
        "apostrophes, Devanagari purna viram '।', Spanish '¿...?' etc.), and proper-noun casing to this "
        f"raw speech transcript{lang_hint}. Do NOT answer it, do NOT translate it, do NOT change any words "
        "or meaning—return ONLY the cleaned transcript text.\n\n"
        f"{raw}"
    )

    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.0},
    }

    async with httpx.AsyncClient(timeout=3.6) as client:
        for model in ("gemini-3-flash-preview", "gemini-3.5-flash-lite"):
            try:
                resp = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                    json=payload,
                )
                if resp.status_code != 200:
                    continue
                parts = ((resp.json().get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
                cleaned = " ".join(str(p.get("text", "")) for p in parts).strip()
                # Guard against weird runaway outputs
                if cleaned and len(cleaned) <= max(len(raw) * 1.8, len(raw) + 40):
                    return cleaned
            except Exception:
                continue
    return raw


async def summarize_conversation_to_note(
    conv: dict[str, Any],
    messages: list[dict[str, Any]],
    user_id: str | None = None,
) -> dict[str, Any]:
    """Summarize a conversation using the active AI model (or local fallback) and save to notes/."""
    title = f"Summary - {conv.get('title') or 'Chat'}"
    transcript_lines: list[str] = []
    for m in messages:
        if m.get("provider") == "system":
            continue
        who = "User" if m["role"] == "user" else "MoodyAI"
        content = str(m.get("content") or "").strip()
        if content:
            transcript_lines.append(f"{who}: {content[:1200]}")

    summary_md = ""
    used_mode = "local-fallback"
    if transcript_lines:
        prompt = (
            "Create a clear, concise, well-structured Markdown summary of this conversation "
            "with sections for Overview, Key Points, Decisions/Takeaways, and Next Steps (if any). "
            "Do NOT call any tools—just return the Markdown summary text directly.\n\n"
            + "\n\n".join(transcript_lines)
        )
        try:
            res = await run_chat([{"role": "user", "content": prompt}], conversation_id=None, conversation_mode=False)
            candidate = (res.get("content") or "").strip()
            if candidate:
                summary_md = candidate
                used_mode = f"{res.get('provider')}:{res.get('model')}"
        except Exception:
            pass

    if not summary_md:
        summary_md = build_local_fallback_summary(conv, messages)

    note = notes_tools.create_note(title=title, content=summary_md, tags=["summary", "chat"], user_id=user_id)
    return {
        **note,
        "download_url": f"/api/notes/{note['filename']}/download",
        "generated_by": used_mode,
    }
