"""FastAPI backend for RaithaMithra: STT, Gemini Agent + Tool Calling, edge-tts, RAG, Weather & Mandi."""

from __future__ import annotations

import logging
import os
import re
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from backend.config import ROOT_DIR, get_settings
from backend.farm import advisor as farm_advisor
from backend.farm import service as farm_service
from backend.farm import storage as farm_storage
from backend.rag.store import RagStore
from backend.services.agent import FarmingAgent
from backend.services.exotel_voicebot import handle_exotel_voicebot
from backend.services.stt import transcribe_audio
from backend.services.tts import synthesize_speech
from backend.tools.mandi import list_sample_mandi
from backend.tools.weather import get_weather_forecast

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

rag_store: RagStore | None = None
agent: FarmingAgent | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global rag_store, agent
    farm_storage.init_db()
    rag_store = RagStore()
    agent = FarmingAgent(rag_store=rag_store)
    yield


app = FastAPI(title="RaithaMithra API", version="1.0.0", lifespan=lifespan)

# Configure CORS with security restrictions
settings = get_settings()
origins = os.getenv(
    "ALLOWED_ORIGINS",
    f"http://{settings.host}:{settings.port},http://localhost:8000,http://127.0.0.1:8000"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Accept", "Authorization"],
)

# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.perf_counter()
    response = await call_next(request)
    duration = (time.perf_counter() - start_time) * 1000
    logger.info(
        f"{request.method} {request.url.path} "
        f"status={response.status_code} duration={duration:.2f}ms"
    )
    return response


# Input validation helpers
def validate_farmer_id(farmer_id: str | None) -> str:
    """Validate and sanitize farmer_id."""
    if not farmer_id:
        raise HTTPException(status_code=400, detail="farmer_id is required")
    
    clean = farmer_id.strip()
    if not clean:
        raise HTTPException(status_code=400, detail="farmer_id cannot be empty")
    
    if len(clean) > 100:
        raise HTTPException(status_code=400, detail="farmer_id too long (max 100 chars)")
    
    if not re.match(r'^[a-zA-Z0-9_-]+$', clean):
        raise HTTPException(status_code=400, detail="farmer_id contains invalid characters")
    
    return clean


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    lang: str = Field(default="en", pattern="^(en|hi|kn|ta)$")
    farmer_id: str = Field(default="", max_length=100)
    farm_context: bool = Field(default=False)
    
    @field_validator('question')
    @classmethod
    def sanitize_question(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError('Question cannot be empty')
        return clean


class FarmPlanRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)
    lang: str = Field(default="en", pattern="^(en|hi|kn|ta)$")
    farmer_id: str = Field(..., min_length=1, max_length=100)


class FarmCompleteRequest(BaseModel):
    farmer_id: str = Field(..., min_length=1, max_length=100)
    lang: str = Field(default="en", pattern="^(en|hi|kn|ta)$")


class TtsRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    lang: str = Field(default="en", pattern="^(en|hi|kn|ta)$")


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
        "farm_reminders": True,
    }


@app.post("/api/ask")
async def api_ask(payload: AskRequest) -> dict[str, Any]:
    farm_answer = await farm_advisor.answer_farm_question(
        question=payload.question,
        lang=payload.lang,
        farmer_id=payload.farmer_id,
    )
    if farm_answer is not None:
        return farm_answer
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    question = payload.question
    if payload.farm_context:
        question = farm_advisor.enrich_with_plot(question, payload.farmer_id, payload.lang)
    return await agent.answer(question=question, lang=payload.lang)


@app.post("/api/farm/plan")
async def api_farm_plan(payload: FarmPlanRequest) -> dict[str, Any]:
    farmer_id = validate_farmer_id(payload.farmer_id)
    return await farm_service.create_plan(
        text=payload.text,
        lang=payload.lang,
        farmer_id=farmer_id,
    )


@app.get("/api/farm")
async def api_farm(
    farmer_id: str = Query(..., min_length=1),
    lang: str = "en",
) -> dict[str, Any]:
    validated_id = validate_farmer_id(farmer_id)
    return await farm_service.get_plan(farmer_id=validated_id, lang=lang)


@app.post("/api/farm/tasks/{task_id}/complete")
async def api_farm_complete(task_id: int, payload: FarmCompleteRequest) -> dict[str, Any]:
    farmer_id = validate_farmer_id(payload.farmer_id)
    return await farm_service.complete_task(
        task_id=task_id,
        farmer_id=farmer_id,
        lang=payload.lang,
    )


@app.post("/api/farm/tasks/{task_id}/postpone")
async def api_farm_postpone(task_id: int, payload: FarmCompleteRequest) -> dict[str, Any]:
    farmer_id = validate_farmer_id(payload.farmer_id)
    return await farm_service.postpone_task(
        task_id=task_id,
        farmer_id=farmer_id,
        lang=payload.lang,
    )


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
async def api_mandi(market: str = "") -> dict[str, Any]:
    return {"market": market or "all", "items": list_sample_mandi(market=market)}


@app.websocket("/api/exotel/voicebot")
async def api_exotel_voicebot(websocket: WebSocket) -> None:
    await handle_exotel_voicebot(
        websocket=websocket,
        agent=agent,
        transcribe_fn=transcribe_audio,
        synthesize_fn=synthesize_speech,
    )


assets_dir = Path(ROOT_DIR) / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@app.get("/")
async def serve_index() -> FileResponse:
    return FileResponse(str(Path(ROOT_DIR) / "index.html"))
