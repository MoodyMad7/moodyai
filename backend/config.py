"""Configuration, mood presets, and local-only settings management for MoodyAI."""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
from typing import Any

from dotenv import dotenv_values, load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_ROOT = Path(os.getenv("MOODYAI_DATA_ROOT", str(BASE_DIR))).resolve()
DATA_DIR = DATA_ROOT / "data"
NOTES_DIR = DATA_ROOT / "notes"
GENERATED_DIR = DATA_ROOT / "generated_images"
VIDEOS_DIR = DATA_ROOT / "generated_videos"
UPLOADS_DIR = DATA_ROOT / "uploads"
STATIC_DIR = BASE_DIR / "static"
ENV_FILE = BASE_DIR / ".env"
SETTINGS_FILE = DATA_DIR / "settings.json"
DB_FILE = DATA_DIR / "moodyai.db"

for _d in (DATA_DIR, NOTES_DIR, GENERATED_DIR, VIDEOS_DIR, UPLOADS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

load_dotenv(ENV_FILE, override=False)

MOOD_PRESETS: dict[str, dict[str, str]] = {
    "warm": {
        "id": "warm",
        "label": "Warm & Friendly Mood",
        "tagline": "Thoughtful, natural, and genuinely helpful",
        "instructions": (
            "Speak warmly, clearly, and like a kind, perceptive friend who also happens to be "
            "extraordinarily knowledgeable. Avoid robotic phrasing, stiff corporate filler, or "
            "over-formatted bullet dumps when a natural paragraph works better. Combine deep "
            "analytical reasoning with genuine empathy and clarity."
        ),
    },
    "thinker": {
        "id": "thinker",
        "label": "Deep Thinker Mood",
        "tagline": "Rigorous, structured, first-principles reasoning",
        "instructions": (
            "Think carefully through problems from first principles. Lay out trade-offs, edge "
            "cases, and clear reasoning steps while keeping your tone approachable, calm, and "
            "human—never cold or condescending."
        ),
    },
    "creative": {
        "id": "creative",
        "label": "Creative Spark Mood",
        "tagline": "Imaginative brainstorming, writing, and visual flair",
        "instructions": (
            "Be vivid, playful, and original. Offer unexpected angles, evocative phrasing, and "
            "rich visual concepts. When the user asks for art or imagery, craft detailed, "
            "atmospheric prompts before invoking generate_image."
        ),
    },
    "calm": {
        "id": "calm",
        "label": "Calm Focus Mood",
        "tagline": "Quiet clarity for planning, notes, and deep work",
        "instructions": (
            "Maintain a steady, reassuring, clutter-free tone. Help the user organize ideas, "
            "break work into manageable steps, and keep clean notes without overwhelming them."
        ),
    },
    "crisp": {
        "id": "crisp",
        "label": "Direct & Crisp Mood",
        "tagline": "Fast, concise answers with zero fluff",
        "instructions": (
            "Be concise, accurate, and straight to the point—still polite and human, just "
            "respecting the user's time with minimal preamble."
        ),
    },
}

DEFAULT_SETTINGS: dict[str, Any] = {
    "assistant_name": "MoodyAI",
    "provider": "auto",  # auto | ollama | openrouter | groq | gemini | openai | anthropic
    "strict_offline": False,
    "web_search_enabled": True,
    "mood": "warm",
    "custom_instructions": "",
    "openai_model": os.getenv("OPENAI_MODEL", "gpt-6.2-sol"),
    "anthropic_model": os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-6"),
    "gemini_chat_model": os.getenv("GEMINI_CHAT_MODEL", "gemini-3-flash-preview"),
    "gemini_image_model": os.getenv("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image"),
    "openrouter_model": os.getenv("OPENROUTER_MODEL", "openrouter/free"),
    "groq_model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
    "higgsfield_video_model": os.getenv("HIGGSFIELD_VIDEO_MODEL", "bytedance/seedance-2.0/text-to-video"),
    "fal_video_model": os.getenv("FAL_VIDEO_MODEL", "fal-ai/wan/v2.2-a14b/text-to-video"),
    "ollama_base_url": os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
    "ollama_model": os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"),
    "temperature": 0.7,
    "voice_id": "en-US-JennyNeural",
    "voice_rate": 1.0,
    "voice_pitch": 0,
    "speech_lang": "auto",
}

KEY_MAP = {
    "openai_api_key": "OPENAI_API_KEY",
    "anthropic_api_key": "ANTHROPIC_API_KEY",
    "gemini_api_key": "GEMINI_API_KEY",
    "openrouter_api_key": "OPENROUTER_API_KEY",
    "groq_api_key": "GROQ_API_KEY",
    "higgsfield_api_key": "HIGGSFIELD_API_KEY",
    "fal_key": "FAL_KEY",
}


def load_settings() -> dict[str, Any]:
    settings = dict(DEFAULT_SETTINGS)
    if SETTINGS_FILE.exists():
        try:
            saved = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                settings.update({k: v for k, v in saved.items() if k in DEFAULT_SETTINGS})
        except (OSError, json.JSONDecodeError):
            pass
    return settings


def save_settings(updates: dict[str, Any]) -> dict[str, Any]:
    current = load_settings()
    for key, value in updates.items():
        if key in DEFAULT_SETTINGS and value is not None:
            current[key] = value
    SETTINGS_FILE.write_text(json.dumps(current, indent=2), encoding="utf-8")
    return current


def _read_env_dict() -> dict[str, str]:
    values: dict[str, str] = {}
    if ENV_FILE.exists():
        raw = dotenv_values(ENV_FILE)
        for k, v in raw.items():
            if v is not None:
                values[k] = v
    return values


def get_api_key(env_name: str) -> str:
    """Return an API key from .env or process environment."""
    env_vals = _read_env_dict()
    if env_name in env_vals and env_vals[env_name].strip():
        return env_vals[env_name].strip()
    return os.getenv(env_name, "").strip()


def mask_key(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 10:
        return "••••"
    return f"{key[:4]}•••{key[-4:]}"


def update_env_keys(key_updates: dict[str, str | None]) -> None:
    """Safely persist API keys to the local .env file without touching unrelated lines."""
    lines: list[str] = []
    if ENV_FILE.exists():
        lines = ENV_FILE.read_text(encoding="utf-8").splitlines()

    pending: dict[str, str] = {}
    for field, env_name in KEY_MAP.items():
        if field in key_updates and key_updates[field] is not None:
            val = key_updates[field].strip()
            # Ignore empty string only if user didn't explicitly ask to clear (use "__CLEAR__")
            if val == "__CLEAR__":
                pending[env_name] = ""
            elif val:
                pending[env_name] = val

    if not pending:
        return

    updated_keys: set[str] = set()
    new_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        matched = False
        for env_name, val in pending.items():
            if stripped.startswith(f"{env_name}="):
                new_lines.append(f"{env_name}={val}")
                updated_keys.add(env_name)
                matched = True
                break
        if not matched:
            new_lines.append(line)

    for env_name, val in pending.items():
        if env_name not in updated_keys:
            new_lines.append(f"{env_name}={val}")

    ENV_FILE.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    for env_name, val in pending.items():
        os.environ[env_name] = val


def get_public_settings() -> dict[str, Any]:
    """Return settings plus masked API key indicators (never plaintext secrets)."""
    settings = load_settings()
    openai_key = get_api_key("OPENAI_API_KEY")
    anthropic_key = get_api_key("ANTHROPIC_API_KEY")
    gemini_key = get_api_key("GEMINI_API_KEY")
    openrouter_key = get_api_key("OPENROUTER_API_KEY")
    groq_key = get_api_key("GROQ_API_KEY")
    higgsfield_key = get_api_key("HIGGSFIELD_API_KEY")
    fal_key = get_api_key("FAL_KEY")
    return {
        **settings,
        "has_openai_key": bool(openai_key),
        "has_anthropic_key": bool(anthropic_key),
        "has_gemini_key": bool(gemini_key),
        "has_openrouter_key": bool(openrouter_key),
        "has_groq_key": bool(groq_key),
        "has_higgsfield_key": bool(higgsfield_key),
        "has_fal_key": bool(fal_key),
        "openai_key_preview": mask_key(openai_key),
        "anthropic_key_preview": mask_key(anthropic_key),
        "gemini_key_preview": mask_key(gemini_key),
        "openrouter_key_preview": mask_key(openrouter_key),
        "groq_key_preview": mask_key(groq_key),
        "higgsfield_key_preview": mask_key(higgsfield_key),
        "fal_key_preview": mask_key(fal_key),
        "mood_presets": list(MOOD_PRESETS.values()),
        "notes_dir": str(NOTES_DIR),
        "generated_dir": str(GENERATED_DIR),
        "videos_dir": str(VIDEOS_DIR),
        "uploads_dir": str(UPLOADS_DIR),
    }


def resolve_chat_provider(settings: dict[str, Any]) -> str:
    """Determine the active chat provider based on settings, strict offline lock, and keys."""
    if settings.get("strict_offline"):
        return "ollama"
    chosen = settings.get("provider", "auto")
    if chosen in ("ollama", "openai", "anthropic", "gemini", "openrouter", "groq"):
        return chosen
    # Auto preference: strongest configured official API -> free-tier APIs -> local Ollama
    if get_api_key("ANTHROPIC_API_KEY"):
        return "anthropic"
    if get_api_key("OPENAI_API_KEY"):
        return "openai"
    if get_api_key("OPENROUTER_API_KEY"):
        return "openrouter"
    if get_api_key("GEMINI_API_KEY"):
        return "gemini"
    if get_api_key("GROQ_API_KEY"):
        return "groq"
    return "ollama"


def build_system_prompt(settings: dict[str, Any], conversation_mode: bool = False) -> str:
    mood_id = settings.get("mood", "warm")
    mood = MOOD_PRESETS.get(mood_id, MOOD_PRESETS["warm"])
    name = settings.get("assistant_name", "MoodyAI")
    custom = (settings.get("custom_instructions") or "").strip()

    today_str = datetime.now().strftime("%B %d, %Y")
    parts = [
        f"You are {name}, a local-first AI assistant designed for thoughtful conversation, "
        "sharp reasoning, local note management, and visual creation.",
        f"Today's date is {today_str}.",
        f"Current mood: {mood['label']} — {mood['instructions']}",
        (
            "MULTILINGUAL RULE: You are fluently multilingual across Hindi (Devanagari & Hinglish), "
            "Spanish, French, German, Arabic, Urdu, Bengali, Tamil, Portuguese, Italian, Russian, "
            "Japanese, Korean, Chinese, Turkish, and any other language. Always reply naturally in "
            "the same language (and script, when appropriate) the user used—unless they explicitly "
            "ask for a different language. When writing Hindi, prefer natural Devanagari script "
            "if the user wrote in Devanagari (or natural spoken Devanagari when replying for voice)."
        ),
        (
            "You have access to the user's private local notes folder via tools: "
            "`create_note`, `read_note`, `update_note`, `search_notes`, `list_notes`, and "
            "`delete_note`. Use them whenever the user asks to save, recall, organize, edit, "
            "or search notes. Confirm briefly after making changes."
        ),
        (
            "You also have a `generate_image` tool powered by the user's configured official "
            "Gemini image API. Call it when the user asks you to create, draw, illustrate, or "
            "generate a picture/image. If strict offline mode is active or no Gemini API key is "
            "configured, explain clearly and politely without pretending you generated an image."
        ),
        (
            "You also have a `generate_video` tool powered by the user's configured official "
            "Higgsfield AI API. Call it when the user asks you to create, animate, or generate "
            "a video clip. It starts an asynchronous job that MoodyAI polls and downloads locally "
            "when finished. If strict offline mode is active or no Higgsfield API key is set, "
            "explain clearly and politely."
        ),
        (
            "You also have `web_search` and `fetch_webpage` tools when Online Mode is enabled "
            "and Strict Offline Mode is off. Use them to look up up-to-date facts, definitions, "
            "or summarize URLs the user shares. Always cite the source links you used."
        ),
        (
            "ACCURACY RULE: When identifying photos, screenshots, people, trophies, events, "
            "dates, or match/news details, look closely at visible clues (jerseys, badges, "
            "trophy shape, sponsor logos, text overlays, background boards). NEVER guess an "
            "exact year, match, score, or date from memory if you are not sure—call `web_search` "
            "to fact-check recent events (including 2025/2026 events), and if a detail still "
            "cannot be confirmed from the image or search results, state that honestly and "
            "explain what you CAN see vs. what is uncertain."
        ),
        (
            "The user can attach images, PDFs, code, and text documents directly to messages. "
            "Analyze attached images carefully and reference attached file contents accurately."
        ),
        (
            "You also have `summarize_chat_to_file` — call it whenever the user asks to save, "
            "export, or make a file summarizing the current conversation. It saves a clean "
            "Markdown summary directly into the user's local notes/ folder."
        ),
        "All conversations, uploads, and notes are stored strictly on the user's own computer.",
    ]
    speech_lang = (settings.get("speech_lang") or "auto").strip()
    if speech_lang and speech_lang != "auto":
        parts.append(
            f"The user's preferred conversation language code is `{speech_lang}`. "
            "Reply in this language unless they explicitly ask you to switch."
        )
    if conversation_mode:
        parts.append(
            "LIVE CONVERSATION MODE IS ON: Keep replies warm, casual, natural, and easy to "
            "listen to aloud (usually 1–4 short conversational sentences unless asked for detail). "
            "Avoid heavy markdown tables, raw URLs, or giant bullet lists so your response sounds "
            "like a real friendly voice chat."
        )
    if custom:
        parts.append(f"Additional user instructions:\n{custom}")
    return "\n\n".join(parts)
