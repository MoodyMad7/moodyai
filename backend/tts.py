"""Free multilingual neural text-to-speech for MoodyAI using edge-tts.

Includes 48 verified male & female voices across 16 languages, including Microsoft's
Multilingual Neural voices (which pronounce mixed-language sentences seamlessly) plus
automatic native-voice switching based on Unicode script & common language markers.
"""

from __future__ import annotations

import asyncio
import io
import re
from typing import Any, AsyncIterator

from .config import load_settings

VOICE_CATALOG: list[dict[str, str]] = [
    # English — Multilingual Neural (seamless mixed-language pronunciation!)
    {"id": "en-US-AvaMultilingualNeural", "name": "Ava Multilingual", "gender": "female", "lang": "en-US", "accent": "Multi · US", "style": "Natural, speaks multiple languages"},
    {"id": "en-US-EmmaMultilingualNeural", "name": "Emma Multilingual", "gender": "female", "lang": "en-US", "accent": "Multi · US", "style": "Soft, speaks multiple languages"},
    {"id": "en-US-AndrewMultilingualNeural", "name": "Andrew Multilingual", "gender": "male", "lang": "en-US", "accent": "Multi · US", "style": "Warm, speaks multiple languages"},
    {"id": "en-US-BrianMultilingualNeural", "name": "Brian Multilingual", "gender": "male", "lang": "en-US", "accent": "Multi · US", "style": "Friendly, speaks multiple languages"},
    # English — Regional Neural voices
    {"id": "en-US-AriaNeural", "name": "Aria", "gender": "female", "lang": "en-US", "accent": "EN · US", "style": "Warm & expressive"},
    {"id": "en-US-JennyNeural", "name": "Jenny", "gender": "female", "lang": "en-US", "accent": "EN · US", "style": "Clear & helpful"},
    {"id": "en-GB-SoniaNeural", "name": "Sonia", "gender": "female", "lang": "en-GB", "accent": "EN · UK", "style": "Calm & warm"},
    {"id": "en-GB-LibbyNeural", "name": "Libby", "gender": "female", "lang": "en-GB", "accent": "EN · UK", "style": "Bright & upbeat"},
    {"id": "en-IN-NeerjaNeural", "name": "Neerja", "gender": "female", "lang": "en-IN", "accent": "EN · India", "style": "Warm & clear"},
    {"id": "en-AU-NatashaNeural", "name": "Natasha", "gender": "female", "lang": "en-AU", "accent": "EN · AU", "style": "Relaxed & natural"},
    {"id": "en-IE-EmilyNeural", "name": "Emily", "gender": "female", "lang": "en-IE", "accent": "EN · IE", "style": "Gentle storyteller"},
    {"id": "en-US-GuyNeural", "name": "Guy", "gender": "male", "lang": "en-US", "accent": "EN · US", "style": "Clear & classic"},
    {"id": "en-US-ChristopherNeural", "name": "Christopher", "gender": "male", "lang": "en-US", "accent": "EN · US", "style": "Deep & calm"},
    {"id": "en-GB-RyanNeural", "name": "Ryan", "gender": "male", "lang": "en-GB", "accent": "EN · UK", "style": "Polished & friendly"},
    {"id": "en-GB-ThomasNeural", "name": "Thomas", "gender": "male", "lang": "en-GB", "accent": "EN · UK", "style": "Warm & thoughtful"},
    {"id": "en-IN-PrabhatNeural", "name": "Prabhat", "gender": "male", "lang": "en-IN", "accent": "EN · India", "style": "Clear & friendly"},
    {"id": "en-AU-WilliamNeural", "name": "William", "gender": "male", "lang": "en-AU", "accent": "EN · AU", "style": "Easygoing & warm"},
    {"id": "en-CA-LiamNeural", "name": "Liam", "gender": "male", "lang": "en-CA", "accent": "EN · CA", "style": "Balanced & crisp"},
    # Hindi (हिन्दी)
    {"id": "hi-IN-SwaraNeural", "name": "Swara", "gender": "female", "lang": "hi-IN", "accent": "Hindi", "style": "Native Hindi female"},
    {"id": "hi-IN-MadhurNeural", "name": "Madhur", "gender": "male", "lang": "hi-IN", "accent": "Hindi", "style": "Native Hindi male"},
    # Spanish (Español)
    {"id": "es-ES-ElviraNeural", "name": "Elvira", "gender": "female", "lang": "es-ES", "accent": "Spanish · ES", "style": "Native Spanish female"},
    {"id": "es-ES-AlvaroNeural", "name": "Alvaro", "gender": "male", "lang": "es-ES", "accent": "Spanish · ES", "style": "Native Spanish male"},
    {"id": "es-MX-DaliaNeural", "name": "Dalia", "gender": "female", "lang": "es-MX", "accent": "Spanish · MX", "style": "Warm Latin female"},
    {"id": "es-MX-JorgeNeural", "name": "Jorge", "gender": "male", "lang": "es-MX", "accent": "Spanish · MX", "style": "Warm Latin male"},
    # French (Français)
    {"id": "fr-FR-YvetteNeural", "name": "Yvette", "gender": "female", "lang": "fr-FR", "accent": "French", "style": "Native French female"},
    {"id": "fr-FR-YvesNeural", "name": "Yves", "gender": "male", "lang": "fr-FR", "accent": "French", "style": "Native French male"},
    # German (Deutsch)
    {"id": "de-DE-TanjaNeural", "name": "Tanja", "gender": "female", "lang": "de-DE", "accent": "German", "style": "Native German female"},
    {"id": "de-DE-ChristophNeural", "name": "Christoph", "gender": "male", "lang": "de-DE", "accent": "German", "style": "Native German male"},
    # Arabic (العربية)
    {"id": "ar-SA-ZariyahNeural", "name": "Zariyah", "gender": "female", "lang": "ar-SA", "accent": "Arabic", "style": "Native Arabic female"},
    {"id": "ar-SA-HamedNeural", "name": "Hamed", "gender": "male", "lang": "ar-SA", "accent": "Arabic", "style": "Native Arabic male"},
    # Portuguese (Português)
    {"id": "pt-BR-FranciscaNeural", "name": "Francisca", "gender": "female", "lang": "pt-BR", "accent": "Portuguese", "style": "Native Portuguese female"},
    {"id": "pt-BR-AntonioNeural", "name": "Antonio", "gender": "male", "lang": "pt-BR", "accent": "Portuguese", "style": "Native Portuguese male"},
    # Japanese (日本語)
    {"id": "ja-JP-NanamiNeural", "name": "Nanami", "gender": "female", "lang": "ja-JP", "accent": "Japanese", "style": "Native Japanese female"},
    {"id": "ja-JP-KeitaNeural", "name": "Keita", "gender": "male", "lang": "ja-JP", "accent": "Japanese", "style": "Native Japanese male"},
    # Korean (한국어)
    {"id": "ko-KR-SunHiNeural", "name": "SunHi", "gender": "female", "lang": "ko-KR", "accent": "Korean", "style": "Native Korean female"},
    {"id": "ko-KR-InJoonNeural", "name": "InJoon", "gender": "male", "lang": "ko-KR", "accent": "Korean", "style": "Native Korean male"},
    # Chinese (中文)
    {"id": "zh-CN-XiaoxiaoNeural", "name": "Xiaoxiao", "gender": "female", "lang": "zh-CN", "accent": "Chinese", "style": "Native Mandarin female"},
    {"id": "zh-CN-YunxiNeural", "name": "Yunxi", "gender": "male", "lang": "zh-CN", "accent": "Chinese", "style": "Native Mandarin male"},
    # Italian (Italiano)
    {"id": "it-IT-IsabellaNeural", "name": "Isabella", "gender": "female", "lang": "it-IT", "accent": "Italian", "style": "Native Italian female"},
    {"id": "it-IT-DiegoNeural", "name": "Diego", "gender": "male", "lang": "it-IT", "accent": "Italian", "style": "Native Italian male"},
    # Russian (Русский)
    {"id": "ru-RU-SvetlanaNeural", "name": "Svetlana", "gender": "female", "lang": "ru-RU", "accent": "Russian", "style": "Native Russian female"},
    {"id": "ru-RU-DmitryNeural", "name": "Dmitry", "gender": "male", "lang": "ru-RU", "accent": "Russian", "style": "Native Russian male"},
    # Bengali (বাংলা)
    {"id": "bn-IN-TanishaaNeural", "name": "Tanishaa", "gender": "female", "lang": "bn-IN", "accent": "Bengali", "style": "Native Bengali female"},
    {"id": "bn-IN-BashkarNeural", "name": "Bashkar", "gender": "male", "lang": "bn-IN", "accent": "Bengali", "style": "Native Bengali male"},
    # Tamil (தமிழ்)
    {"id": "ta-IN-PallaviNeural", "name": "Pallavi", "gender": "female", "lang": "ta-IN", "accent": "Tamil", "style": "Native Tamil female"},
    {"id": "ta-IN-ValluvarNeural", "name": "Valluvar", "gender": "male", "lang": "ta-IN", "accent": "Tamil", "style": "Native Tamil male"},
    # Urdu (اردو)
    {"id": "ur-PK-UzmaNeural", "name": "Uzma", "gender": "female", "lang": "ur-PK", "accent": "Urdu", "style": "Native Urdu female"},
    {"id": "ur-PK-AsadNeural", "name": "Asad", "gender": "male", "lang": "ur-PK", "accent": "Urdu", "style": "Native Urdu male"},
    # Turkish (Türkçe)
    {"id": "tr-TR-EmelNeural", "name": "Emel", "gender": "female", "lang": "tr-TR", "accent": "Turkish", "style": "Native Turkish female"},
    {"id": "tr-TR-AhmetNeural", "name": "Ahmet", "gender": "male", "lang": "tr-TR", "accent": "Turkish", "style": "Native Turkish male"},
]

VOICE_BY_ID = {v["id"]: v for v in VOICE_CATALOG}

# Native fallback voice pair per language prefix (female, male)
NATIVE_DEFAULTS: dict[str, tuple[str, str]] = {
    "hi": ("hi-IN-SwaraNeural", "hi-IN-MadhurNeural"),
    "es": ("es-ES-ElviraNeural", "es-ES-AlvaroNeural"),
    "fr": ("fr-FR-YvetteNeural", "fr-FR-YvesNeural"),
    "de": ("de-DE-TanjaNeural", "de-DE-ChristophNeural"),
    "ar": ("ar-SA-ZariyahNeural", "ar-SA-HamedNeural"),
    "pt": ("pt-BR-FranciscaNeural", "pt-BR-AntonioNeural"),
    "ja": ("ja-JP-NanamiNeural", "ja-JP-KeitaNeural"),
    "ko": ("ko-KR-SunHiNeural", "ko-KR-InJoonNeural"),
    "zh": ("zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural"),
    "it": ("it-IT-IsabellaNeural", "it-IT-DiegoNeural"),
    "ru": ("ru-RU-SvetlanaNeural", "ru-RU-DmitryNeural"),
    "bn": ("bn-IN-TanishaaNeural", "bn-IN-BashkarNeural"),
    "ta": ("ta-IN-PallaviNeural", "ta-IN-ValluvarNeural"),
    "ur": ("ur-PK-UzmaNeural", "ur-PK-AsadNeural"),
    "tr": ("tr-TR-EmelNeural", "tr-TR-AhmetNeural"),
}

_SCRIPT_DETECTORS: list[tuple[str, re.Pattern[str]]] = [
    ("hi", re.compile(r"[\u0900-\u097F]")),  # Devanagari (Hindi)
    ("bn", re.compile(r"[\u0980-\u09FF]")),  # Bengali
    ("ta", re.compile(r"[\u0B80-\u0BFF]")),  # Tamil
    ("ja", re.compile(r"[\u3040-\u30FF]")),  # Hiragana / Katakana
    ("ko", re.compile(r"[\uAC00-\uD7AF]")),  # Hangul
    ("zh", re.compile(r"[\u4E00-\u9FFF]")),  # CJK Han
    ("ru", re.compile(r"[\u0400-\u04FF]")),  # Cyrillic
    ("ar", re.compile(r"[\u0600-\u06FF]")),  # Arabic script (distinguish Urdu below)
]


def _detect_lang_code(text: str) -> str | None:
    """Detect non-English script or prominent Latin-language diacritics/stop-words."""
    for code, pat in _SCRIPT_DETECTORS:
        hits = len(pat.findall(text))
        if hits >= 2:
            if code == "ar" and any(ch in text for ch in "ٹڈڑںےھپچژگ"):
                return "ur"
            return code

    lower = text.lower()
    if any(ch in lower for ch in "ñ¿¡"):
        return "es"
    if any(ch in lower for ch in "çœàèéêëîïôùûü") and re.search(r"\b(je|vous|nous|avec|est|dans|bonjour|merci|pour|une)\b", lower):
        return "fr"
    if re.search(r"\b(bonjour|merci|comment|vous|nous|avec|pourquoi|très|bien)\b", lower):
        return "fr"
    if re.search(r"\b(hola|gracias|cómo|estás|buenos|días|porque|también|qué|para)\b", lower):
        return "es"
    if re.search(r"\b(hallo|danke|wie|geht|nicht|und|ich|sie|sehr|guten)\b", lower) or any(ch in lower for ch in "ßäöü"):
        return "de"
    if re.search(r"\b(obrigado|olá|você|não|como|está|muito|para|bom)\b", lower) or any(ch in lower for ch in "ãõ"):
        return "pt"
    if re.search(r"\b(ciao|grazie|come|stai|buongiorno|sono|molto|perché)\b", lower):
        return "it"
    if re.search(r"\b(merhaba|teşekkür|nasıl|evet|hayır|çok|günaydın)\b", lower) or any(ch in lower for ch in "ğşıİ"):
        return "tr"
    return None


def pick_voice_for_text(text: str, preferred_voice_id: str, lang_hint: str | None = None) -> str:
    """Keep user's selected voice, or auto-switch to a matching native voice for non-English text."""
    voice = VOICE_BY_ID.get(preferred_voice_id) or VOICE_BY_ID["en-US-AvaMultilingualNeural"]
    gender_idx = 1 if voice["gender"] == "male" else 0
    is_multilingual = "Multilingual" in voice["id"]

    # Explicit non-auto language hint overrides English-only voices
    hint_prefix = (lang_hint or "").strip().lower().split("-")[0]
    if hint_prefix in NATIVE_DEFAULTS and not voice["lang"].lower().startswith(hint_prefix):
        if not is_multilingual:
            return NATIVE_DEFAULTS[hint_prefix][gender_idx]

    detected = _detect_lang_code(text)
    if detected and detected in NATIVE_DEFAULTS:
        # If current voice already belongs to that language, keep it!
        if voice["lang"].lower().startswith(detected):
            return voice["id"]
        # For non-Latin scripts (Hindi, Arabic, Urdu, Japanese, Korean, Chinese, Bengali, Tamil, Russian)
        # ALWAYS prefer a native voice for crisp, authentic pronunciation!
        if detected in ("hi", "bn", "ta", "ar", "ur", "ja", "ko", "zh", "ru"):
            return NATIVE_DEFAULTS[detected][gender_idx]
        # For Latin languages, switch if the chosen voice isn't already multilingual
        if not is_multilingual:
            return NATIVE_DEFAULTS[detected][gender_idx]

    return voice["id"]


def list_voices() -> list[dict[str, str]]:
    return VOICE_CATALOG


def _format_rate(rate: float) -> str:
    pct = max(-35, min(50, round((float(rate) - 1.0) * 100)))
    return f"{pct:+d}%"


def _format_pitch(pitch_pct: int) -> str:
    clamped = max(-25, min(25, int(pitch_pct)))
    return f"{clamped:+d}Hz"


FIRST_CHUNK_TIMEOUT_S = 6.0


def resolve_voice(
    text: str,
    voice_id: str | None = None,
    lang: str | None = None,
) -> tuple[str, str]:
    """Validate text and resolve (clean_text, actual_voice_id)."""
    settings = load_settings()
    if settings.get("strict_offline"):
        raise RuntimeError("Strict Offline Mode blocks neural TTS. Browser offline voice will be used.")

    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("No text provided for speech synthesis.")
    if len(clean_text) > 4000:
        clean_text = clean_text[:4000]

    preferred = (voice_id or settings.get("voice_id") or "en-US-JennyNeural").strip()
    if preferred not in VOICE_BY_ID:
        preferred = "en-US-JennyNeural"

    lang_hint = lang if lang and lang != "auto" else settings.get("speech_lang")
    actual_voice = pick_voice_for_text(clean_text, preferred, lang_hint if lang_hint != "auto" else None)
    return clean_text, actual_voice


async def open_mp3_stream(
    text: str,
    voice_id: str | None = None,
    rate: float = 1.0,
    pitch: int = 0,
    lang: str | None = None,
    first_chunk_timeout: float = FIRST_CHUNK_TIMEOUT_S,
) -> tuple[AsyncIterator[bytes], str]:
    """Open an edge-tts MP3 stream and wait up to `first_chunk_timeout`s for the first byte.

    Returning the first chunk eagerly guarantees fast failure (never a 30s hang) and lets
    FastAPI stream audio bytes to the browser as they arrive.
    """
    clean_text, actual_voice = resolve_voice(text, voice_id=voice_id, lang=lang)

    import edge_tts

    communicate = edge_tts.Communicate(
        text=clean_text,
        voice=actual_voice,
        rate=_format_rate(rate),
        pitch=_format_pitch(pitch),
    )
    raw_iter = communicate.stream().__aiter__()

    async def _next_audio_chunk() -> bytes | None:
        while True:
            try:
                chunk = await raw_iter.__anext__()
            except StopAsyncIteration:
                return None
            if chunk.get("type") == "audio" and chunk.get("data"):
                return bytes(chunk["data"])

    try:
        first_chunk = await asyncio.wait_for(_next_audio_chunk(), timeout=first_chunk_timeout)
    except asyncio.TimeoutError as exc:
        raise RuntimeError(f"Neural TTS timed out after {first_chunk_timeout:.0f}s.") from exc

    if not first_chunk:
        raise RuntimeError("No audio returned from neural TTS.")

    async def _gen() -> AsyncIterator[bytes]:
        yield first_chunk
        while True:
            try:
                nxt = await asyncio.wait_for(_next_audio_chunk(), timeout=12.0)
            except asyncio.TimeoutError:
                break
            if not nxt:
                break
            yield nxt

    return _gen(), actual_voice


async def synthesize_mp3(
    text: str,
    voice_id: str | None = None,
    rate: float = 1.0,
    pitch: int = 0,
    lang: str | None = None,
) -> tuple[bytes, str]:
    """Synthesize spoken MP3 audio using edge-tts; returns (mp3_bytes, actual_voice_id)."""
    stream, actual_voice = await open_mp3_stream(
        text=text, voice_id=voice_id, rate=rate, pitch=pitch, lang=lang
    )
    buf = io.BytesIO()
    async for chunk in stream:
        buf.write(chunk)
    return buf.getvalue(), actual_voice
