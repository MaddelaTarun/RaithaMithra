"""Tests for Exotel Voicebot WebSocket integration, VAD, and FFmpeg audio conversion."""

from __future__ import annotations

import asyncio
import base64
import io
import json
import math
import struct
import subprocess
import wave
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend import main as backend_main
from backend.services.exotel_voicebot import (
    EXOTEL_FRAME_ALIGN_BYTES,
    EXOTEL_MAX_CHUNK_BYTES,
    EXOTEL_MIN_CHUNK_BYTES,
    UtteranceDetector,
    active_sessions,
    chunk_pcm_for_exotel,
    compute_pcm_rms,
    mp3_to_pcm,
    pcm_to_wav,
)


def _generate_sine_pcm(freq_hz: float, duration_ms: int, sample_rate: int = 8000, amplitude: int = 6000) -> bytes:
    num_samples = int(sample_rate * duration_ms / 1000)
    frames = bytearray()
    for i in range(num_samples):
        val = int(amplitude * math.sin(2.0 * math.pi * freq_hz * i / sample_rate))
        frames.extend(struct.pack("<h", max(-32768, min(32767, val))))
    return bytes(frames)


def _generate_silence_pcm(duration_ms: int, sample_rate: int = 8000) -> bytes:
    num_samples = int(sample_rate * duration_ms / 1000)
    return b"\x00\x00" * num_samples


def _generate_test_mp3(duration_sec: float = 0.8) -> bytes:
    """Create a real MP3 byte payload via FFmpeg for deterministic conversion tests."""
    proc = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=440:sample_rate=24000:duration={duration_sec}",
            "-f",
            "mp3",
            "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    assert proc.stdout, "FFmpeg failed to generate test MP3 bytes"
    return proc.stdout


def test_pcm_to_wav_and_exotel_chunking():
    pcm = _generate_sine_pcm(440.0, duration_ms=500, sample_rate=8000)
    wav_bytes = pcm_to_wav(pcm, sample_rate=8000, channels=1, sample_width=2)

    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 8000
        assert wf.readframes(wf.getnframes()) == pcm

    # Chunking must strictly follow Exotel rules: 3200..100000 bytes, multiple of 320 bytes
    chunks = chunk_pcm_for_exotel(pcm + b"\x01\x02\x03\x04")
    assert len(chunks) >= 2
    for chunk in chunks:
        assert EXOTEL_MIN_CHUNK_BYTES <= len(chunk) <= EXOTEL_MAX_CHUNK_BYTES
        assert len(chunk) % EXOTEL_FRAME_ALIGN_BYTES == 0


def test_ffmpeg_mp3_to_pcm_conversion():
    mp3_bytes = _generate_test_mp3(duration_sec=0.8)

    pcm_8k = asyncio.run(mp3_to_pcm(mp3_bytes, sample_rate=8000))
    # 0.8s @ 8000 Hz, 16-bit mono ~= 12,800 bytes
    assert 11_000 <= len(pcm_8k) <= 15_000
    assert len(pcm_8k) % 2 == 0
    assert compute_pcm_rms(pcm_8k) > 1000.0

    pcm_16k = asyncio.run(mp3_to_pcm(mp3_bytes, sample_rate=16000))
    assert 22_000 <= len(pcm_16k) <= 30_000
    assert len(pcm_16k) % 2 == 0


def test_utterance_detector_end_of_speech_and_noise_rejection():
    detector = UtteranceDetector(sample_rate=8000)

    # Short 100ms noise spike followed by silence should NOT trigger an utterance
    assert detector.push_frame(_generate_sine_pcm(500.0, 100, 8000, amplitude=3000)) is None
    for _ in range(10):
        assert detector.push_frame(_generate_silence_pcm(100, 8000)) is None

    # Valid 600ms speech followed by 900ms silence MUST trigger once
    assert detector.push_frame(_generate_silence_pcm(200, 8000)) is None
    for _ in range(6):
        assert detector.push_frame(_generate_sine_pcm(440.0, 100, 8000, amplitude=5000)) is None

    utterance = None
    for _ in range(9):
        res = detector.push_frame(_generate_silence_pcm(100, 8000))
        if res is not None:
            utterance = res
            break

    assert utterance is not None
    assert len(utterance) >= 8000 * 2 * 1.4  # pre-roll + speech + trailing silence


def test_exotel_voicebot_websocket_flow_and_pesticide_safety():
    sample_mp3 = _generate_test_mp3(duration_sec=0.6)
    stt_calls: list[dict] = []
    tts_calls: list[dict] = []

    async def fake_transcribe(audio_bytes: bytes, mime_type: str, lang: str, filename: str):
        stt_calls.append({"size": len(audio_bytes), "mime_type": mime_type, "lang": lang, "filename": filename})
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            assert wf.getnchannels() == 1
            assert wf.getsampwidth() == 2
            assert wf.getframerate() == 8000
        return {
            "text": "ಟೊಮೆಟೊ ಬೆಳೆಗೆ ಕೀಟನಾಶಕ ಪ್ರಮಾಣ ಎಷ್ಟು?",
            "provider": "mock-stt",
            "latency_ms": 42,
        }

    async def fake_synthesize(text: str, lang: str = "en", rate: str = "-10%"):
        tts_calls.append({"text": text, "lang": lang})
        return {"audio_bytes": sample_mp3, "voice": "kn-IN-SapnaNeural", "latency_ms": 25}

    with (
        patch.object(backend_main, "transcribe_audio", fake_transcribe),
        patch.object(backend_main, "synthesize_speech", fake_synthesize),
        TestClient(backend_main.app) as client,
    ):
        # Force deterministic offline RAG/safety path so test never waits on external Gemini network
        assert backend_main.agent is not None
        object.__setattr__(backend_main.agent.settings, "gemini_api_key", "")

        with client.websocket_connect("/api/exotel/voicebot") as ws:
            ws.send_text(json.dumps({"event": "connected", "protocol": "websocket", "version": "1.0.0"}))
            ws.send_text(
                json.dumps(
                    {
                        "event": "start",
                        "sequence_number": 1,
                        "stream_sid": "mz_test_stream_1",
                        "start": {
                            "stream_sid": "mz_test_stream_1",
                            "call_sid": "ca_test_call_1",
                            "account_sid": "ac_test",
                            "from": "+919876543210",
                            "to": "+918047491899",
                            "media_format": {
                                "encoding": "audio/x-raw",
                                "sample_rate": "8000",
                                "bit_rate": "16",
                            },
                        },
                    }
                )
            )

            # Receive welcome greeting media chunks + mark
            welcome_mark = None
            welcome_media_count = 0
            for _ in range(20):
                msg = json.loads(ws.receive_text())
                if msg["event"] == "media":
                    assert msg["stream_sid"] == "mz_test_stream_1"
                    raw = base64.b64decode(msg["media"]["payload"])
                    assert EXOTEL_MIN_CHUNK_BYTES <= len(raw) <= EXOTEL_MAX_CHUNK_BYTES
                    assert len(raw) % EXOTEL_FRAME_ALIGN_BYTES == 0
                    welcome_media_count += 1
                elif msg["event"] == "mark":
                    welcome_mark = msg["mark"]["name"]
                    break
            assert welcome_media_count >= 1
            assert welcome_mark is not None

            # Echo mark back as Exotel does when greeting playback completes
            ws.send_text(
                json.dumps(
                    {
                        "event": "mark",
                        "stream_sid": "mz_test_stream_1",
                        "mark": {"name": welcome_mark},
                    }
                )
            )

            # Send invalid JSON, malformed base64, and DTMF to verify fault tolerance
            ws.send_text("not-valid-json")
            ws.send_text(
                json.dumps(
                    {"event": "media", "stream_sid": "mz_test_stream_1", "media": {"payload": "%%%bad%%%"}}
                )
            )
            ws.send_text(
                json.dumps({"event": "dtmf", "stream_sid": "mz_test_stream_1", "dtmf": {"digit": "1"}})
            )

            # Stream caller speech (600ms) + silence (1000ms) in 100ms PCM chunks
            speech_chunk = base64.b64encode(_generate_sine_pcm(440.0, 100, 8000, amplitude=5500)).decode("ascii")
            silence_chunk = base64.b64encode(_generate_silence_pcm(100, 8000)).decode("ascii")

            for i in range(6):
                ws.send_text(
                    json.dumps(
                        {
                            "event": "media",
                            "sequence_number": 10 + i,
                            "stream_sid": "mz_test_stream_1",
                            "media": {"chunk": 10 + i, "payload": speech_chunk},
                        }
                    )
                )
            for i in range(10):
                ws.send_text(
                    json.dumps(
                        {
                            "event": "media",
                            "sequence_number": 20 + i,
                            "stream_sid": "mz_test_stream_1",
                            "media": {"chunk": 20 + i, "payload": silence_chunk},
                        }
                    )
                )

            # Receive bot reply media chunks + mark
            reply_media_count = 0
            reply_mark = None
            for _ in range(20):
                msg = json.loads(ws.receive_text())
                if msg["event"] == "media":
                    assert msg["stream_sid"] == "mz_test_stream_1"
                    raw = base64.b64decode(msg["media"]["payload"])
                    assert EXOTEL_MIN_CHUNK_BYTES <= len(raw) <= EXOTEL_MAX_CHUNK_BYTES
                    assert len(raw) % EXOTEL_FRAME_ALIGN_BYTES == 0
                    reply_media_count += 1
                elif msg["event"] == "mark":
                    reply_mark = msg["mark"]["name"]
                    break
            assert reply_media_count >= 1
            assert reply_mark is not None

            ws.send_text(json.dumps({"event": "stop", "stream_sid": "mz_test_stream_1"}))

        assert len(stt_calls) == 1
        assert stt_calls[0]["mime_type"] == "audio/wav"
        assert stt_calls[0]["lang"] == "kn"
        # Call 0 = welcome greeting, Call 1 = pesticide safety response in Kannada with helpline
        assert len(tts_calls) == 2
        assert tts_calls[1]["lang"] == "kn"
        assert "1800-180-1551" in tts_calls[1]["text"]
        assert len(active_sessions) == 0


def test_exotel_multiple_concurrent_sessions():
    sample_mp3 = _generate_test_mp3(duration_sec=0.5)

    async def fake_transcribe(audio_bytes: bytes, mime_type: str, lang: str, filename: str):
        return {"text": "PM-KISAN amount?", "provider": "mock-stt", "latency_ms": 10}

    async def fake_synthesize(text: str, lang: str = "en", rate: str = "-10%"):
        return {"audio_bytes": sample_mp3, "voice": "kn-IN-SapnaNeural", "latency_ms": 10}

    with (
        patch.object(backend_main, "transcribe_audio", fake_transcribe),
        patch.object(backend_main, "synthesize_speech", fake_synthesize),
        TestClient(backend_main.app) as client,
    ):
        assert backend_main.agent is not None
        object.__setattr__(backend_main.agent.settings, "gemini_api_key", "")

        with (
            client.websocket_connect("/api/exotel/voicebot") as ws1,
            client.websocket_connect("/api/exotel/voicebot") as ws2,
        ):
            ws1.send_text(
                json.dumps(
                    {
                        "event": "start",
                        "stream_sid": "stream_a",
                        "start": {"stream_sid": "stream_a", "call_sid": "call_a"},
                    }
                )
            )
            ws2.send_text(
                json.dumps(
                    {
                        "event": "start",
                        "stream_sid": "stream_b",
                        "start": {"stream_sid": "stream_b", "call_sid": "call_b"},
                    }
                )
            )

            msg1 = json.loads(ws1.receive_text())
            msg2 = json.loads(ws2.receive_text())
            assert msg1["stream_sid"] == "stream_a"
            assert msg2["stream_sid"] == "stream_b"
            assert len(active_sessions) == 2

            ws1.send_text(json.dumps({"event": "stop", "stream_sid": "stream_a"}))
            ws2.send_text(json.dumps({"event": "stop", "stream_sid": "stream_b"}))

        assert len(active_sessions) == 0
