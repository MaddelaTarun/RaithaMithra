"""Text-to-Speech service powered by edge-tts with Indian regional voices."""

from __future__ import annotations

import time
from typing import Any
import edge_tts

VOICE_MAP = {
    "en": "en-IN-NeerjaNeural",
    "hi": "hi-IN-SwaraNeural",
    "kn": "kn-IN-SapnaNeural",
    "ta": "ta-IN-PallaviNeural",
}


async def synthesize_speech(text: str, lang: str = "en", rate: str = "-10%") -> dict[str, Any]:
    """Synthesize text to MP3 bytes using edge-tts (~0.9x speaking rate for clarity).

    Returns {"audio_bytes": bytes, "voice": str, "latency_ms": int} or {"error": str}.
    """
    clean_text = (text or "").strip()
    if not clean_text:
        return {"error": "No text provided for speech synthesis."}

    voice = VOICE_MAP.get(lang, VOICE_MAP["en"])
    t0 = time.perf_counter()
    try:
        communicate = edge_tts.Communicate(clean_text, voice=voice, rate=rate)
        chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio" and chunk.get("data"):
                chunks.append(chunk["data"])
        audio_bytes = b"".join(chunks)
        if not audio_bytes:
            return {"error": "edge-tts returned empty audio."}
        latency_ms = int((time.perf_counter() - t0) * 1000)
        return {
            "audio_bytes": audio_bytes,
            "voice": voice,
            "latency_ms": latency_ms,
        }
    except Exception as exc:
        return {"error": f"TTS synthesis failed: {exc}"}
