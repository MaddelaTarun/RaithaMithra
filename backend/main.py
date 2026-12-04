"""FastAPI backend for RaithaMithra: STT, Gemini Agent + Tool Calling, edge-tts, RAG, Weather & Mandi."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.config import ROOT_DIR, get_settings
from backend.farm import advisor as farm_advisor
from backend.farm import service as farm_service
from backend.farm import storage as farm_storage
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
    farm_storage.init_db()
    rag_store = RagStore()
    agent = FarmingAgent(rag_store=rag_store)
    yield


app = FastAPI(title="RaithaMithra API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str
    lang: str = "en"
    farmer_id: str = ""


class FarmPlanRequest(BaseModel):
    text: str
    lang: str = "en"
    farmer_id: str


class FarmCompleteRequest(BaseModel):
    farmer_id: str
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
    return await agent.answer(question=payload.question, lang=payload.lang)


@app.post("/api/farm/plan")
async def api_farm_plan(payload: FarmPlanRequest) -> dict[str, Any]:
    if not payload.farmer_id.strip():
        raise HTTPException(status_code=400, detail="farmer_id is required")
    return await farm_service.create_plan(
        text=payload.text,
        lang=payload.lang,
        farmer_id=payload.farmer_id.strip(),
    )


@app.get("/api/farm")
async def api_farm(
    farmer_id: str = Query(..., min_length=1),
    lang: str = "en",
) -> dict[str, Any]:
    return await farm_service.get_plan(farmer_id=farmer_id.strip(), lang=lang)


@app.post("/api/farm/tasks/{task_id}/complete")
async def api_farm_complete(task_id: int, payload: FarmCompleteRequest) -> dict[str, Any]:
    if not payload.farmer_id.strip():
        raise HTTPException(status_code=400, detail="farmer_id is required")
    return await farm_service.complete_task(
        task_id=task_id,
        farmer_id=payload.farmer_id.strip(),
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
async def api_mandi(market: str = "Kolar") -> dict[str, Any]:
    return {"market": market, "items": list_sample_mandi(market=market)}


assets_dir = Path(ROOT_DIR) / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@app.get("/")
async def serve_index() -> FileResponse:
    return FileResponse(str(Path(ROOT_DIR) / "index.html"))
