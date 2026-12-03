"""Text-to-Speech service: Sarvam AI (if configured), edge-tts, and Google TTS fallback."""

from __future__ import annotations

import base64
import os
import re
import time
from typing import Any

import edge_tts
import httpx

VOICE_MAP = {
    "en": "en-IN-NeerjaNeural",
    "hi": "hi-IN-SwaraNeural",
    "kn": "kn-IN-SapnaNeural",
    "ta": "ta-IN-PallaviNeural",
}

SARVAM_LANG_MAP = {
    "en": "en-IN",
    "hi": "hi-IN",
    "kn": "kn-IN",
    "ta": "ta-IN",
}


def _chunk_text(text: str, max_len: int = 180) -> list[str]:
    parts = re.split(r"(?<=[.!?।\n])\s+", text.strip())
    chunks: list[str] = []
    cur = ""
    for part in parts:
        if not part:
            continue
        if len(cur) + len(part) + 1 <= max_len:
            cur = f"{cur} {part}".strip()
        else:
            if cur:
                chunks.append(cur)
            while len(part) > max_len:
                chunks.append(part[:max_len])
                part = part[max_len:]
            cur = part
    if cur:
        chunks.append(cur)
    return chunks or [text[:max_len]]


async def _synthesize_sarvam(text: str, lang: str, api_key: str) -> bytes:
    payload = {
        "inputs": [text[:500]],
        "target_language_code": SARVAM_LANG_MAP.get(lang, "en-IN"),
        "model": "bulbul:v2",
    }
    headers = {"api-subscription-key": api_key, "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post("https://api.sarvam.ai/text-to-speech", json=payload, headers=headers)
        resp.raise_for_status()
        audios = resp.json().get("audios") or []
        if not audios:
            raise ValueError("Sarvam TTS returned empty audio.")
        return base64.b64decode(audios[0])


async def _synthesize_google_tts(text: str, lang: str) -> bytes:
    tl = lang if lang in VOICE_MAP else "en"
    chunks = _chunk_text(text)
    audio_parts: list[bytes] = []
    headers = {"User-Agent": "Mozilla/5.0"}
    async with httpx.AsyncClient(timeout=12.0, headers=headers) as client:
        for chunk in chunks:
            resp = await client.get(
                "https://translate.google.com/translate_tts",
                params={"ie": "UTF-8", "client": "tw-ob", "tl": tl, "q": chunk},
            )
            resp.raise_for_status()
            if resp.content:
                audio_parts.append(resp.content)
    return b"".join(audio_parts)


async def synthesize_speech(text: str, lang: str = "en", rate: str = "-10%") -> dict[str, Any]:
    """Synthesize text to audio bytes in the requested language."""
    clean_text = (text or "").strip()
    if not clean_text:
        return {"error": "No text provided for speech synthesis."}

    target_lang = lang if lang in VOICE_MAP else "en"
    voice = VOICE_MAP[target_lang]
    t0 = time.perf_counter()

    sarvam_key = os.getenv("SARVAM_API_KEY", "").strip()
    if sarvam_key:
        try:
            audio_bytes = await _synthesize_sarvam(clean_text, target_lang, sarvam_key)
            return {
                "audio_bytes": audio_bytes,
                "voice": f"sarvam-{SARVAM_LANG_MAP[target_lang]}",
                "latency_ms": int((time.perf_counter() - t0) * 1000),
            }
        except Exception:
            pass

    try:
        communicate = edge_tts.Communicate(clean_text, voice=voice, rate=rate)
        chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio" and chunk.get("data"):
                chunks.append(chunk["data"])
        audio_bytes = b"".join(chunks)
        if audio_bytes:
            return {
                "audio_bytes": audio_bytes,
                "voice": voice,
                "latency_ms": int((time.perf_counter() - t0) * 1000),
            }
    except Exception:
        pass

    try:
        audio_bytes = await _synthesize_google_tts(clean_text, target_lang)
        if not audio_bytes:
            return {"error": "TTS returned empty audio."}
        return {
            "audio_bytes": audio_bytes,
            "voice": f"gtts-{target_lang}",
            "latency_ms": int((time.perf_counter() - t0) * 1000),
        }
    except Exception as exc:
        return {"error": f"TTS synthesis failed: {exc}"}
