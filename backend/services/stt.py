"""Speech-to-Text service: Groq Whisper (if GROQ_API_KEY is set) or Gemini Audio."""

from __future__ import annotations

import time
from typing import Any
import httpx
from google import genai
from google.genai import types

from backend.config import get_settings

GROQ_STT_URL = "https://api.groq.com/openai/v1/audio/transcriptions"

LANG_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
    "ta": "Tamil",
}


async def _transcribe_groq(audio_bytes: bytes, filename: str, mime_type: str, lang: str, api_key: str) -> str:
    files = {"file": (filename or "audio.webm", audio_bytes, mime_type or "audio/webm")}
    data = {
        "model": "whisper-large-v3-turbo",
        "language": lang if lang in LANG_NAMES else "en",
        "response_format": "json",
    }
    headers = {"Authorization": f"Bearer {api_key}"}
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(GROQ_STT_URL, headers=headers, data=data, files=files)
        resp.raise_for_status()
        return (resp.json().get("text") or "").strip()


async def _transcribe_gemini(audio_bytes: bytes, mime_type: str, lang: str, api_key: str, model: str) -> str:
    client = genai.Client(api_key=api_key)
    lang_label = LANG_NAMES.get(lang, "English")
    prompt = (
        f"Transcribe the spoken audio accurately in {lang_label}. "
        "Return ONLY the exact transcript text with no quotes, labels, or extra commentary. "
        "If the audio is silent or unintelligible, return an empty string."
    )
    response = await client.aio.models.generate_content(
        model=model,
        contents=[
            prompt,
            types.Part.from_bytes(data=audio_bytes, mime_type=mime_type or "audio/webm"),
        ],
        config=types.GenerateContentConfig(temperature=0.0),
    )
    return (response.text or "").strip()


async def transcribe_audio(
    audio_bytes: bytes,
    mime_type: str = "audio/webm",
    lang: str = "en",
    filename: str = "recording.webm",
) -> dict[str, Any]:
    """Transcribe audio bytes using Groq Whisper or Gemini Audio."""
    if not audio_bytes or len(audio_bytes) < 200:
        return {"error": "Empty or too short audio recording."}

    settings = get_settings()
    clean_mime = (mime_type or "audio/webm").split(";")[0].strip()
    t0 = time.perf_counter()

    if settings.groq_api_key:
        try:
            text = await _transcribe_groq(audio_bytes, filename, clean_mime, lang, settings.groq_api_key)
            latency_ms = int((time.perf_counter() - t0) * 1000)
            if not text:
                return {"error": "No speech detected in audio."}
            return {"text": text, "provider": "groq-whisper", "latency_ms": latency_ms}
        except Exception as exc:
            if not settings.gemini_api_key:
                return {"error": f"Groq STT failed: {exc}"}

    if settings.gemini_api_key:
        try:
            text = await _transcribe_gemini(
                audio_bytes, clean_mime, lang, settings.gemini_api_key, settings.gemini_model
            )
            latency_ms = int((time.perf_counter() - t0) * 1000)
            if not text:
                return {"error": "No speech detected in audio."}
            return {"text": text, "provider": "gemini-audio", "latency_ms": latency_ms}
        except Exception as exc:
            return {"error": f"Gemini STT failed: {exc}"}

    return {"error": "No STT API key configured. Set GEMINI_API_KEY or GROQ_API_KEY in .env."}
