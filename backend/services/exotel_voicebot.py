"""Exotel Voicebot bidirectional WebSocket service for RaithaMithra.

Implements Exotel's AgentStream / Voicebot WebSocket protocol:
- Incoming JSON events: connected, start, media, dtmf, mark, stop
- Outgoing JSON commands: media, mark, clear
- Incoming audio: Base64-encoded raw 16-bit signed little-endian mono PCM (s16le)
- Outgoing audio: Base64-encoded s16le mono PCM chunked as multiples of 320 bytes (>= 3.2 KB, <= 100 KB)
"""

from __future__ import annotations

import asyncio
import base64
from collections import deque
from dataclasses import dataclass, field
import io
import json
import logging
import time
from typing import Any, Awaitable, Callable
import uuid
import wave

from fastapi import WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState
import numpy as np

from backend.services.agent import FarmingAgent
from backend.services.stt import transcribe_audio
from backend.services.tts import synthesize_speech

logger = logging.getLogger(__name__)

SUPPORTED_SAMPLE_RATES = {8000, 16000, 24000}
DEFAULT_SAMPLE_RATE = 8000
DEFAULT_LANG = "kn"
SUPPORTED_LANGS = {"en", "hi", "kn", "ta"}

# Exotel outgoing PCM constraints: 3.2 KB <= chunk <= 100 KB, multiple of 320 bytes
EXOTEL_MIN_CHUNK_BYTES = 3200
EXOTEL_MAX_CHUNK_BYTES = 100_000
EXOTEL_FRAME_ALIGN_BYTES = 320
EXOTEL_DEFAULT_CHUNK_BYTES = 6400

# Voice Activity Detection (VAD) defaults for 16-bit telephony PCM
DEFAULT_SPEECH_RMS_THRESHOLD = 400.0
DEFAULT_PRE_ROLL_MS = 300.0
DEFAULT_MIN_SPEECH_MS = 350.0
DEFAULT_SILENCE_TIMEOUT_MS = 900.0
DEFAULT_MAX_UTTERANCE_MS = 15000.0

WELCOME_MESSAGES = {
    "kn": "ನಮಸ್ಕಾರ! ರೈತಮಿತ್ರ ಕೃಷಿ ಸಹಾಯಕಕ್ಕೆ ಸ್ವಾಗತ. ಹವಾಮಾನ, ಮಂಡಿ ಬೆಲೆ ಅಥವಾ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳ ಬಗ್ಗೆ ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಕೇಳಿ.",
    "en": "Namaskara! Welcome to RaithaMithra farming assistant. Please ask your question about weather, mandi prices, or government schemes.",
    "hi": "नमस्कार! रयतमित्र कृषि सहायक में आपका स्वागत है। मौसम, मंडी भाव या सरकारी योजनाओं के बारे में अपना प्रश्न पूछें।",
    "ta": "வணக்கம்! ரைதமித்ரா வேளாண் உதவியாளருக்கு வரவேற்கிறோம். வானிலை, மண்டி விலை அல்லது அரசு திட்டங்கள் குறித்து உங்கள் கேள்வியைக் கேளுங்கள்.",
}

RETRY_MESSAGES = {
    "kn": "ಕ್ಷಮಿಸಿ, ನಿಮ್ಮ ಧ್ವನಿ ಸ್ಪಷ್ಟವಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೊಮ್ಮೆ ಕೇಳಿ.",
    "en": "Sorry, I could not hear that clearly. Please ask your question again.",
    "hi": "क्षमा करें, आपकी आवाज़ स्पष्ट नहीं सुनाई दी। कृपया अपना प्रश्न फिर से पूछें।",
    "ta": "மன்னிக்கவும், உங்கள் குரல் தெளிவாகக் கேட்கவில்லை. தயவுசெய்து மீண்டும் கேளுங்கள்.",
}

TranscribeFn = Callable[..., Awaitable[dict[str, Any]]]
SynthesizeFn = Callable[..., Awaitable[dict[str, Any]]]


def _parse_sample_rate(value: Any, fallback: int = DEFAULT_SAMPLE_RATE) -> int:
    try:
        rate = int(str(value).strip())
        if rate in SUPPORTED_SAMPLE_RATES:
            return rate
    except (TypeError, ValueError):
        pass
    return fallback


def compute_pcm_rms(pcm_bytes: bytes) -> float:
    """Compute RMS amplitude of 16-bit signed little-endian mono PCM audio."""
    usable = len(pcm_bytes) - (len(pcm_bytes) % 2)
    if usable <= 0:
        return 0.0
    samples = np.frombuffer(pcm_bytes[:usable], dtype="<i2").astype(np.float32)
    return float(np.sqrt(np.mean(samples * samples)))


def pcm_to_wav(
    pcm_bytes: bytes,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    channels: int = 1,
    sample_width: int = 2,
) -> bytes:
    """Wrap raw s16le mono PCM bytes in a RIFF WAV container for STT."""
    if not pcm_bytes:
        raise ValueError("Cannot convert empty PCM buffer to WAV.")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


async def mp3_to_pcm(mp3_bytes: bytes, sample_rate: int = DEFAULT_SAMPLE_RATE) -> bytes:
    """Convert MP3 bytes from TTS into Exotel-compatible raw s16le mono PCM via FFmpeg."""
    if not mp3_bytes:
        raise ValueError("Cannot convert empty MP3 audio to PCM.")

    rate = _parse_sample_rate(sample_rate)
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "mp3",
        "-i",
        "pipe:0",
        "-f",
        "s16le",
        "-acodec",
        "pcm_s16le",
        "-ac",
        "1",
        "-ar",
        str(rate),
        "pipe:1",
    ]
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("FFmpeg executable not found on PATH.") from exc

    stdout, stderr = await proc.communicate(input=mp3_bytes)
    if proc.returncode != 0:
        err_detail = stderr.decode("utf-8", errors="replace").strip() or f"exit code {proc.returncode}"
        raise RuntimeError(f"FFmpeg MP3-to-PCM conversion failed: {err_detail}")
    if not stdout:
        raise RuntimeError("FFmpeg produced empty PCM output.")
    return stdout


def chunk_pcm_for_exotel(
    pcm_bytes: bytes,
    chunk_size: int = EXOTEL_DEFAULT_CHUNK_BYTES,
    min_chunk_size: int = EXOTEL_MIN_CHUNK_BYTES,
    max_chunk_size: int = EXOTEL_MAX_CHUNK_BYTES,
    frame_align: int = EXOTEL_FRAME_ALIGN_BYTES,
) -> list[bytes]:
    """Split raw PCM into Exotel-compliant chunks (3.2 KB..100 KB, multiple of 320 bytes)."""
    if not pcm_bytes:
        return []

    aligned_chunk = max(min_chunk_size, min(chunk_size, max_chunk_size))
    aligned_chunk = (aligned_chunk // frame_align) * frame_align
    if aligned_chunk < min_chunk_size:
        aligned_chunk = min_chunk_size

    chunks: list[bytes] = []
    for offset in range(0, len(pcm_bytes), aligned_chunk):
        piece = pcm_bytes[offset : offset + aligned_chunk]
        if len(piece) < min_chunk_size:
            pad_len = min_chunk_size - len(piece)
            piece = piece + (b"\x00" * pad_len)
        elif len(piece) % frame_align != 0:
            pad_len = frame_align - (len(piece) % frame_align)
            piece = piece + (b"\x00" * pad_len)
        chunks.append(piece)
    return chunks


class UtteranceDetector:
    """Energy-based end-of-speech detector for incoming telephony PCM frames."""

    def __init__(
        self,
        sample_rate: int = DEFAULT_SAMPLE_RATE,
        rms_threshold: float = DEFAULT_SPEECH_RMS_THRESHOLD,
        pre_roll_ms: float = DEFAULT_PRE_ROLL_MS,
        min_speech_ms: float = DEFAULT_MIN_SPEECH_MS,
        silence_timeout_ms: float = DEFAULT_SILENCE_TIMEOUT_MS,
        max_utterance_ms: float = DEFAULT_MAX_UTTERANCE_MS,
    ) -> None:
        self.sample_rate = sample_rate
        self.rms_threshold = rms_threshold
        self.pre_roll_ms = pre_roll_ms
        self.min_speech_ms = min_speech_ms
        self.silence_timeout_ms = silence_timeout_ms
        self.max_utterance_ms = max_utterance_ms

        self._pre_roll: deque[tuple[bytes, float]] = deque()
        self._pre_roll_total_ms: float = 0.0
        self._speech_chunks: list[bytes] = []
        self._in_speech: bool = False
        self._voiced_ms: float = 0.0
        self._total_ms: float = 0.0
        self._silence_ms: float = 0.0

    def reset(self) -> None:
        """Reset detector state between turns."""
        self._pre_roll.clear()
        self._pre_roll_total_ms = 0.0
        self._speech_chunks.clear()
        self._in_speech = False
        self._voiced_ms = 0.0
        self._total_ms = 0.0
        self._silence_ms = 0.0

    def _frame_duration_ms(self, pcm_bytes: bytes) -> float:
        bytes_per_sec = self.sample_rate * 2  # 16-bit mono
        if bytes_per_sec <= 0:
            return 0.0
        return (len(pcm_bytes) / bytes_per_sec) * 1000.0

    def push_frame(self, pcm_bytes: bytes) -> bytes | None:
        """Feed a PCM frame; returns complete utterance PCM bytes when speech ends."""
        if not pcm_bytes:
            return None

        dur_ms = self._frame_duration_ms(pcm_bytes)
        if dur_ms <= 0:
            return None

        rms = compute_pcm_rms(pcm_bytes)
        is_voiced = rms >= self.rms_threshold

        if not self._in_speech:
            if is_voiced:
                self._in_speech = True
                self._speech_chunks = [chunk for chunk, _ in self._pre_roll]
                self._speech_chunks.append(pcm_bytes)
                self._voiced_ms = dur_ms
                self._total_ms = self._pre_roll_total_ms + dur_ms
                self._silence_ms = 0.0
                self._pre_roll.clear()
                self._pre_roll_total_ms = 0.0
            else:
                self._pre_roll.append((pcm_bytes, dur_ms))
                self._pre_roll_total_ms += dur_ms
                while self._pre_roll_total_ms > self.pre_roll_ms and self._pre_roll:
                    _, dropped_ms = self._pre_roll.popleft()
                    self._pre_roll_total_ms -= dropped_ms
            return None

        self._speech_chunks.append(pcm_bytes)
        self._total_ms += dur_ms

        if is_voiced:
            self._voiced_ms += dur_ms
            self._silence_ms = 0.0
        else:
            self._silence_ms += dur_ms

        reached_silence_end = self._silence_ms >= self.silence_timeout_ms
        reached_max_len = self._total_ms >= self.max_utterance_ms

        if reached_silence_end or reached_max_len:
            if self._voiced_ms >= self.min_speech_ms:
                utterance = b"".join(self._speech_chunks)
                self.reset()
                return utterance
            self.reset()
        return None


@dataclass
class ExotelCallSession:
    """Isolated per-call state for an active Exotel Voicebot WebSocket session."""

    session_id: str
    websocket: WebSocket
    sample_rate: int = DEFAULT_SAMPLE_RATE
    lang: str = DEFAULT_LANG
    stream_sid: str = ""
    call_sid: str = ""
    account_sid: str = ""
    caller: str = ""
    callee: str = ""
    encoding: str = "audio/x-raw"
    bit_rate: int = 16
    custom_parameters: dict[str, Any] = field(default_factory=dict)
    send_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    utterance_queue: asyncio.Queue[bytes] = field(default_factory=lambda: asyncio.Queue(maxsize=4))
    detector: UtteranceDetector = field(init=False)
    pending_mark: str | None = None
    playback_deadline: float = 0.0
    stopped: bool = False

    def __post_init__(self) -> None:
        self.detector = UtteranceDetector(sample_rate=self.sample_rate)

    def configure_from_start(self, payload: dict[str, Any]) -> None:
        """Apply call metadata and negotiated media format from Exotel's start event."""
        start_obj = payload.get("start") or {}
        self.stream_sid = (
            payload.get("stream_sid")
            or payload.get("streamSid")
            or start_obj.get("stream_sid")
            or start_obj.get("streamSid")
            or self.stream_sid
        )
        self.call_sid = (
            start_obj.get("call_sid")
            or start_obj.get("callSid")
            or payload.get("call_sid")
            or payload.get("callSid")
            or self.call_sid
        )
        self.account_sid = start_obj.get("account_sid") or start_obj.get("accountSid") or ""
        self.caller = str(start_obj.get("from") or "")
        self.callee = str(start_obj.get("to") or "")

        custom_params = start_obj.get("custom_parameters") or {}
        if isinstance(custom_params, dict):
            self.custom_parameters = dict(custom_params)
            custom_lang = str(custom_params.get("lang", "")).strip().lower()
            if custom_lang in SUPPORTED_LANGS:
                self.lang = custom_lang

        media_fmt = start_obj.get("media_format") or {}
        if isinstance(media_fmt, dict):
            if media_fmt.get("encoding"):
                self.encoding = str(media_fmt["encoding"])
            if media_fmt.get("bit_rate"):
                try:
                    self.bit_rate = int(str(media_fmt["bit_rate"]).strip())
                except ValueError:
                    pass
            if media_fmt.get("sample_rate"):
                new_rate = _parse_sample_rate(media_fmt["sample_rate"], fallback=self.sample_rate)
                if new_rate != self.sample_rate:
                    self.sample_rate = new_rate
                    self.detector = UtteranceDetector(sample_rate=self.sample_rate)

    def is_bot_playing(self) -> bool:
        """Return True while outgoing TTS audio is expected to be playing to the caller."""
        if self.pending_mark is None:
            return False
        if time.monotonic() >= self.playback_deadline:
            self.pending_mark = None
            return False
        return True

    def mark_received(self, name: str) -> None:
        """Clear playback lock when Exotel echoes our playback completion mark."""
        if self.pending_mark and (not name or name == self.pending_mark):
            self.pending_mark = None
            self.playback_deadline = 0.0


# Registry of active Exotel call sessions keyed by session_id
active_sessions: dict[str, ExotelCallSession] = {}


async def _safe_send_json(session: ExotelCallSession, message: dict[str, Any]) -> bool:
    """Send JSON over the WebSocket safely, returning False if disconnected."""
    if session.stopped:
        return False
    if session.websocket.client_state != WebSocketState.CONNECTED:
        return False
    async with session.send_lock:
        if session.stopped or session.websocket.client_state != WebSocketState.CONNECTED:
            return False
        try:
            await session.websocket.send_text(json.dumps(message))
            return True
        except (WebSocketDisconnect, RuntimeError):
            session.stopped = True
            return False


async def send_clear_command(session: ExotelCallSession) -> bool:
    """Send an Exotel 'clear' command to flush buffered outgoing audio."""
    if not session.stream_sid:
        return False
    session.pending_mark = None
    session.playback_deadline = 0.0
    return await _safe_send_json(
        session,
        {
            "event": "clear",
            "stream_sid": session.stream_sid,
        },
    )


async def stream_tts_response(
    session: ExotelCallSession,
    text: str,
    synthesize_fn: SynthesizeFn = synthesize_speech,
) -> bool:
    """Synthesize speech, convert MP3 to PCM via FFmpeg, and stream chunks + mark to Exotel."""
    clean_text = (text or "").strip()
    if not clean_text or not session.stream_sid or session.stopped:
        return False

    tts_res = await synthesize_fn(text=clean_text, lang=session.lang)
    if "error" in tts_res:
        logger.warning("Exotel TTS failed (call_sid=%s): %s", session.call_sid, tts_res["error"])
        return False

    try:
        pcm_bytes = await mp3_to_pcm(tts_res["audio_bytes"], sample_rate=session.sample_rate)
    except Exception as exc:
        logger.error("Exotel FFmpeg conversion error (call_sid=%s): %s", session.call_sid, exc)
        return False

    chunks = chunk_pcm_for_exotel(pcm_bytes)
    if not chunks:
        return False

    audio_duration_sec = len(pcm_bytes) / max(1, session.sample_rate * 2)
    mark_name = f"reply_{uuid.uuid4().hex[:10]}"
    session.pending_mark = mark_name
    session.playback_deadline = time.monotonic() + audio_duration_sec + 1.0

    for chunk in chunks:
        if session.stopped:
            return False
        payload_b64 = base64.b64encode(chunk).decode("ascii")
        sent = await _safe_send_json(
            session,
            {
                "event": "media",
                "stream_sid": session.stream_sid,
                "media": {"payload": payload_b64},
            },
        )
        if not sent:
            return False
        await asyncio.sleep(0)

    await _safe_send_json(
        session,
        {
            "event": "mark",
            "stream_sid": session.stream_sid,
            "mark": {"name": mark_name},
        },
    )
    return True


async def _process_utterance(
    session: ExotelCallSession,
    pcm_bytes: bytes,
    agent: FarmingAgent | None,
    transcribe_fn: TranscribeFn,
    synthesize_fn: SynthesizeFn,
) -> None:
    """Convert caller PCM -> WAV -> STT -> FarmingAgent -> TTS -> FFmpeg PCM -> Exotel stream."""
    if session.stopped or not pcm_bytes:
        return

    try:
        wav_bytes = pcm_to_wav(
            pcm_bytes,
            sample_rate=session.sample_rate,
            channels=1,
            sample_width=max(1, session.bit_rate // 8),
        )
    except Exception as exc:
        logger.error("PCM to WAV error (call_sid=%s): %s", session.call_sid, exc)
        return

    stt_res = await transcribe_fn(
        audio_bytes=wav_bytes,
        mime_type="audio/wav",
        lang=session.lang,
        filename="exotel_caller.wav",
    )
    if "error" in stt_res:
        err_text = str(stt_res["error"])
        if "No speech detected" in err_text or "too short" in err_text:
            logger.debug("Exotel STT skipped non-speech (call_sid=%s): %s", session.call_sid, err_text)
            return
        logger.warning("Exotel STT error (call_sid=%s): %s", session.call_sid, err_text)
        await stream_tts_response(
            session,
            RETRY_MESSAGES.get(session.lang, RETRY_MESSAGES[DEFAULT_LANG]),
            synthesize_fn=synthesize_fn,
        )
        return

    transcript = (stt_res.get("text") or "").strip()
    if not transcript:
        return

    logger.info("Exotel caller transcript (call_sid=%s, lang=%s): %s", session.call_sid, session.lang, transcript)

    if agent is None:
        logger.error("FarmingAgent not initialized for Exotel call_sid=%s", session.call_sid)
        return

    try:
        ans = await agent.answer(
            question=transcript,
            lang=session.lang,
            stt_ms=stt_res.get("latency_ms"),
        )
    except Exception as exc:
        logger.error("FarmingAgent error (call_sid=%s): %s", session.call_sid, exc)
        await stream_tts_response(
            session,
            RETRY_MESSAGES.get(session.lang, RETRY_MESSAGES[DEFAULT_LANG]),
            synthesize_fn=synthesize_fn,
        )
        return

    reply_text = (ans.get("text") or "").strip()
    if not reply_text:
        return

    await stream_tts_response(session, reply_text, synthesize_fn=synthesize_fn)


async def _utterance_worker(
    session: ExotelCallSession,
    agent: FarmingAgent | None,
    transcribe_fn: TranscribeFn,
    synthesize_fn: SynthesizeFn,
) -> None:
    """Process queued caller utterances sequentially for a single call session."""
    try:
        while not session.stopped:
            utterance = await session.utterance_queue.get()
            try:
                if not session.stopped:
                    await _process_utterance(
                        session=session,
                        pcm_bytes=utterance,
                        agent=agent,
                        transcribe_fn=transcribe_fn,
                        synthesize_fn=synthesize_fn,
                    )
            finally:
                session.utterance_queue.task_done()
    except asyncio.CancelledError:
        return


def _enqueue_utterance(session: ExotelCallSession, utterance: bytes) -> None:
    if not utterance or session.stopped:
        return
    if session.utterance_queue.full():
        try:
            session.utterance_queue.get_nowait()
            session.utterance_queue.task_done()
        except asyncio.QueueEmpty:
            pass
    try:
        session.utterance_queue.put_nowait(utterance)
    except asyncio.QueueFull:
        pass


async def handle_exotel_voicebot(
    websocket: WebSocket,
    agent: FarmingAgent | None = None,
    transcribe_fn: TranscribeFn = transcribe_audio,
    synthesize_fn: SynthesizeFn = synthesize_speech,
    send_welcome: bool = True,
) -> None:
    """Accept and manage a bidirectional Exotel Voicebot WebSocket call session."""
    await websocket.accept()

    query_rate = websocket.query_params.get("sample-rate") or websocket.query_params.get("sample_rate")
    query_lang = str(websocket.query_params.get("lang", DEFAULT_LANG)).strip().lower()
    initial_lang = query_lang if query_lang in SUPPORTED_LANGS else DEFAULT_LANG
    initial_rate = _parse_sample_rate(query_rate, fallback=DEFAULT_SAMPLE_RATE)

    session_id = uuid.uuid4().hex
    session = ExotelCallSession(
        session_id=session_id,
        websocket=websocket,
        sample_rate=initial_rate,
        lang=initial_lang,
    )
    active_sessions[session_id] = session

    worker_task = asyncio.create_task(
        _utterance_worker(
            session=session,
            agent=agent,
            transcribe_fn=transcribe_fn,
            synthesize_fn=synthesize_fn,
        )
    )
    welcome_task: asyncio.Task[bool] | None = None

    try:
        while not session.stopped:
            try:
                raw_message = await websocket.receive_text()
            except WebSocketDisconnect:
                break

            try:
                payload = json.loads(raw_message)
            except json.JSONDecodeError:
                logger.warning("Ignoring invalid JSON frame on Exotel WebSocket (session=%s)", session_id)
                continue

            if not isinstance(payload, dict):
                continue

            event = str(payload.get("event") or "").strip().lower()

            if event == "connected":
                logger.info(
                    "Exotel WebSocket connected (session=%s, protocol=%s, version=%s)",
                    session_id,
                    payload.get("protocol"),
                    payload.get("version"),
                )
            elif event == "start":
                session.configure_from_start(payload)
                logger.info(
                    "Exotel stream started (session=%s, call_sid=%s, stream_sid=%s, rate=%d, encoding=%s, lang=%s)",
                    session_id,
                    session.call_sid,
                    session.stream_sid,
                    session.sample_rate,
                    session.encoding,
                    session.lang,
                )
                if send_welcome and session.stream_sid:
                    welcome_text = WELCOME_MESSAGES.get(session.lang, WELCOME_MESSAGES[DEFAULT_LANG])
                    welcome_task = asyncio.create_task(
                        stream_tts_response(session, welcome_text, synthesize_fn=synthesize_fn)
                    )
            elif event == "media":
                if not session.stream_sid:
                    session.stream_sid = str(payload.get("stream_sid") or payload.get("streamSid") or "")

                if session.is_bot_playing():
                    continue

                media_obj = payload.get("media") or {}
                b64_payload = media_obj.get("payload") if isinstance(media_obj, dict) else None
                if not b64_payload:
                    continue

                try:
                    pcm_bytes = base64.b64decode(b64_payload, validate=True)
                except Exception:
                    logger.warning("Invalid base64 audio frame (call_sid=%s)", session.call_sid)
                    continue

                utterance = session.detector.push_frame(pcm_bytes)
                if utterance:
                    _enqueue_utterance(session, utterance)
            elif event == "mark":
                mark_obj = payload.get("mark") or {}
                mark_name = str(mark_obj.get("name") or "") if isinstance(mark_obj, dict) else ""
                session.mark_received(mark_name)
            elif event == "dtmf":
                dtmf_obj = payload.get("dtmf") or {}
                digit = str(dtmf_obj.get("digit") or "") if isinstance(dtmf_obj, dict) else ""
                logger.info("Exotel DTMF digit received (call_sid=%s): %s", session.call_sid, digit)
            elif event == "stop":
                logger.info("Exotel stream stopped (session=%s, call_sid=%s)", session_id, session.call_sid)
                session.stopped = True
                break
            else:
                logger.debug("Ignoring unknown Exotel event %r (session=%s)", event, session_id)
    except Exception as exc:
        logger.exception("Unhandled error in Exotel Voicebot session %s: %s", session_id, exc)
    finally:
        session.stopped = True
        if welcome_task and not welcome_task.done():
            welcome_task.cancel()
        worker_task.cancel()
        await asyncio.gather(*(t for t in (welcome_task, worker_task) if t is not None), return_exceptions=True)
        active_sessions.pop(session_id, None)
        logger.info("Exotel session cleaned up (session=%s, call_sid=%s)", session_id, session.call_sid)
