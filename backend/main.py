"""FastAPI backend for RaithaMithra: STT, Gemini Agent + Tool Calling, edge-tts, RAG, Weather & Mandi."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.config import ROOT_DIR, get_settings
from backend.farm import db as farm_db
from backend.farm import intelligence as farm_intelligence
from backend.farm import notifications as farm_notifications
from backend.farm.api import router as farm_router
from backend.rag.store import RagStore
from backend.services.agent import FarmingAgent
from backend.services.stt import transcribe_audio
from backend.services.tts import synthesize_speech
from backend.tools.mandi import list_sample_mandi
from backend.tools.weather import get_weather_forecast

rag_store: RagStore | None = None
agent: FarmingAgent | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global rag_store, agent
    rag_store = RagStore()
    agent = FarmingAgent(rag_store=rag_store)
    farm_db.init_db()
    farm_intelligence.set_rag(rag_store)
    scheduler = None
    if not farm_notifications.scheduler_disabled():
        scheduler = asyncio.create_task(farm_notifications.scheduler_loop())
    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.cancel()
            with suppress(asyncio.CancelledError):
                await scheduler


app = FastAPI(title="RaithaMithra API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(farm_router)


class AskRequest(BaseModel):
    question: str
    lang: str = "en"


class TtsRequest(BaseModel):
    text: str
    lang: str = "en"


@app.get("/api/health")
async def health() -> dict[str, Any]:
    settings = get_settings()
    return {
        "ok": True,
        "gemini_configured": bool(settings.gemini_api_key),
        "groq_configured": bool(settings.groq_api_key),
        "data_gov_configured": bool(settings.data_gov_api_key),
        "rag_docs": len(rag_store.docs) if rag_store else 0,
        "rag_embeddings_ready": bool(rag_store and rag_store.embeddings is not None),
    }


@app.post("/api/ask")
async def api_ask(payload: AskRequest) -> dict[str, Any]:
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    return await agent.answer(question=payload.question, lang=payload.lang)


@app.post("/api/stt")
async def api_stt(
    audio: UploadFile = File(...),
    lang: str = Form("en"),
) -> dict[str, Any]:
    audio_bytes = await audio.read()
    result = await transcribe_audio(
        audio_bytes=audio_bytes,
        mime_type=audio.content_type or "audio/webm",
        lang=lang,
        filename=audio.filename or "recording.webm",
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.post("/api/tts")
async def api_tts(payload: TtsRequest) -> Response:
    result = await synthesize_speech(text=payload.text, lang=payload.lang)
    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
    return Response(
        content=result["audio_bytes"],
        media_type="audio/mpeg",
        headers={
            "X-TTS-Voice": result["voice"],
            "X-TTS-Latency-Ms": str(result["latency_ms"]),
        },
    )


@app.post("/api/voice-ask")
async def api_voice_ask(
    audio: UploadFile = File(...),
    lang: str = Form("en"),
) -> dict[str, Any]:
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    audio_bytes = await audio.read()
    stt_res = await transcribe_audio(
        audio_bytes=audio_bytes,
        mime_type=audio.content_type or "audio/webm",
        lang=lang,
        filename=audio.filename or "recording.webm",
    )
    if "error" in stt_res:
        raise HTTPException(status_code=400, detail=stt_res["error"])

    ans = await agent.answer(
        question=stt_res["text"],
        lang=lang,
        stt_ms=stt_res.get("latency_ms"),
    )
    return {
        "transcript": stt_res["text"],
        "stt_provider": stt_res.get("provider"),
        **ans,
    }


@app.get("/api/weather")
async def api_weather(location: str = "Kolar") -> dict[str, Any]:
    return await get_weather_forecast(location=location)


@app.get("/api/mandi")
async def api_mandi(market: str = "Kolar") -> dict[str, Any]:
    return {"market": market, "items": list_sample_mandi(market=market)}


assets_dir = Path(ROOT_DIR) / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@app.get("/")
async def serve_index() -> FileResponse:
    return FileResponse(str(Path(ROOT_DIR) / "index.html"))
