"""HTTP API for My Farm.

All farm data lives in SQLite. No endpoint fabricates weather, soil or farmer
values; missing data is reported as missing. Raw audio is never stored.
"""

from __future__ import annotations

import uuid
from datetime import date
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.config import ROOT_DIR
from backend.farm import catalog, chat, db, intelligence, notifications
from backend.farm.service import FarmService, get_service
from backend.services.stt import transcribe_audio
from backend.tools.weather import reverse_geocode, search_locations

router = APIRouter(prefix="/api/farm", tags=["farm"])

LANGS = {"en", "hi", "kn", "ta"}
AREA_UNITS = {"acres", "hectares", "guntas"}
SOIL_STATUS = {"verified_lab", "farmer_reported", "estimated_geospatial"}


def _lang(value: str | None) -> str:
    return value if value in LANGS else "en"


def _http(exc: Exception) -> HTTPException:
    text = str(exc)
    status = 404 if "not found" in text.lower() else 400
    return HTTPException(status_code=status, detail=text)


def _farmer(service: FarmService, farmer_id: int) -> dict[str, Any]:
    farmer = service.get_farmer(farmer_id)
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found.")
    return farmer


def _cycle(service: FarmService, cycle_id: int, farmer_id: int | None = None) -> dict[str, Any]:
    cycle = service.get_cycle(cycle_id)
    if not cycle:
        raise HTTPException(status_code=404, detail="Crop not found.")
    if farmer_id is not None and cycle["farmer_id"] != farmer_id:
        raise HTTPException(status_code=404, detail="Crop not found.")
    return cycle


def _field(service: FarmService, field_id: int, farmer_id: int | None = None) -> dict[str, Any]:
    if farmer_id is None:
        with service._conn() as conn:
            field = db.one(conn, "SELECT * FROM fields WHERE id = ?", (field_id,))
        if not field:
            raise HTTPException(status_code=404, detail="Field not found.")
        return field
    field = next((f for f in service.list_fields(farmer_id) if f["id"] == field_id), None)
    if not field:
        raise HTTPException(status_code=404, detail="Field not found.")
    return field


# ---------------- models ----------------

class FarmerIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    phone: str | None = Field(default=None, max_length=20)
    language: str = "en"
    location_name: str | None = Field(default=None, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class FarmIn(BaseModel):
    farmer_id: int
    name: str = Field(min_length=1, max_length=120)
    location_name: str | None = Field(default=None, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class FarmPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    location_name: str | None = Field(default=None, max_length=160)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class FieldIn(BaseModel):
    farm_id: int
    name: str = Field(min_length=1, max_length=120)
    area: float | None = Field(default=None, gt=0, le=10000)
    area_unit: Literal["acres", "hectares", "guntas"] = "acres"
    soil_type: str | None = Field(default=None, max_length=80)
    irrigation_method: str | None = Field(default=None, max_length=80)


class FieldPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    area: float | None = Field(default=None, gt=0, le=10000)
    area_unit: Literal["acres", "hectares", "guntas"] | None = None
    soil_type: str | None = Field(default=None, max_length=80)
    irrigation_method: str | None = Field(default=None, max_length=80)


class CycleIn(BaseModel):
    field_id: int
    crop_name: str = Field(min_length=1, max_length=80)
    variety: str | None = Field(default=None, max_length=80)
    area: float | None = Field(default=None, gt=0, le=10000)
    area_unit: Literal["acres", "hectares", "guntas"] | None = None
    sowing_date: date
    stage: str | None = Field(default=None, max_length=60)
    irrigation_method: str | None = Field(default=None, max_length=80)


class CyclePatch(BaseModel):
    variety: str | None = Field(default=None, max_length=80)
    area: float | None = Field(default=None, gt=0, le=10000)
    area_unit: Literal["acres", "hectares", "guntas"] | None = None
    irrigation_method: str | None = Field(default=None, max_length=80)
    sowing_date: date | None = None


class StageIn(BaseModel):
    stage: str = Field(min_length=1, max_length=60)
    note: str | None = Field(default=None, max_length=240)
    observed_at: date | None = None


class SoilIn(BaseModel):
    field_id: int
    soil_type: str | None = Field(default=None, max_length=80)
    ph: float | None = Field(default=None, ge=0, le=14)
    organic_carbon: float | None = Field(default=None, ge=0, le=100)
    nitrogen: float | None = Field(default=None, ge=0, le=10000)
    phosphorus: float | None = Field(default=None, ge=0, le=10000)
    potassium: float | None = Field(default=None, ge=0, le=10000)
    source: str = Field(min_length=1, max_length=160)
    verification_status: Literal["verified_lab", "farmer_reported", "estimated_geospatial"]
    measured_at: date | None = None


class ObservationIn(BaseModel):
    farmer_id: int
    field_id: int | None = None
    cycle_id: int | None = None
    kind: str = Field(min_length=1, max_length=60)
    note: str | None = Field(default=None, max_length=1000)
    language: str = "en"


class ChatIn(BaseModel):
    farmer_id: int
    text: str = Field(min_length=1, max_length=1000)
    lang: str = "en"


class NotificationAction(BaseModel):
    farmer_id: int
    action: Literal["read", "complete", "snooze", "dismiss"]
    minutes: int = Field(default=60, ge=5, le=1440)


class PrefsIn(BaseModel):
    farmer_id: int
    quiet_start: str = Field(default="21:00", pattern=r"^\d{2}:\d{2}$")
    quiet_end: str = Field(default="06:00", pattern=r"^\d{2}:\d{2}$")
    enabled_categories: list[str] = Field(default_factory=list)


@router.get("/catalog")
def get_catalog() -> dict[str, Any]:
    return catalog.catalog()


# ---------------- farmers / farms / fields ----------------

@router.post("/farmers")
def create_farmer(payload: FarmerIn) -> dict[str, Any]:
    service = get_service()
    try:
        return service.create_farmer(payload.name, payload.phone, _lang(payload.language),
                                     payload.location_name, payload.latitude, payload.longitude)
    except ValueError as exc:
        raise _http(exc)


@router.get("/farmers")
def list_farmers() -> dict[str, Any]:
    return {"farmers": get_service().list_farmers()}


@router.get("/farmers/{farmer_id}")
def get_farmer(farmer_id: int) -> dict[str, Any]:
    return _farmer(get_service(), farmer_id)


@router.post("/farms")
def create_farm(payload: FarmIn) -> dict[str, Any]:
    try:
        return get_service().create_farm(payload.farmer_id, payload.name, payload.location_name,
                                         payload.latitude, payload.longitude)
    except ValueError as exc:
        raise _http(exc)


@router.get("/farms")
def list_farms(farmer_id: int = Query(...)) -> dict[str, Any]:
    service = get_service()
    _farmer(service, farmer_id)
    return {"farms": service.list_farms(farmer_id)}


@router.patch("/farms/{farm_id}")
def update_farm(farm_id: int, payload: FarmPatch) -> dict[str, Any]:
    try:
        return get_service().update_farm(farm_id, **payload.model_dump(exclude_none=True))
    except ValueError as exc:
        raise _http(exc)


@router.post("/fields")
def create_field(payload: FieldIn) -> dict[str, Any]:
    try:
        return get_service().create_field(payload.farm_id, payload.name, payload.area,
                                          payload.area_unit, payload.soil_type,
                                          payload.irrigation_method)
    except ValueError as exc:
        raise _http(exc)


@router.get("/fields")
def list_fields(farmer_id: int = Query(...)) -> dict[str, Any]:
    service = get_service()
    _farmer(service, farmer_id)
    return {"fields": service.list_fields(farmer_id)}


@router.patch("/fields/{field_id}")
def update_field(field_id: int, payload: FieldPatch) -> dict[str, Any]:
    try:
        return get_service().update_field(field_id, **payload.model_dump(exclude_none=True))
    except ValueError as exc:
        raise _http(exc)


# ---------------- crop cycles ----------------

@router.post("/cycles")
def create_cycle(payload: CycleIn) -> dict[str, Any]:
    try:
        return get_service().create_cycle(
            payload.field_id, payload.crop_name, payload.variety, payload.area,
            payload.area_unit, payload.sowing_date.isoformat(), payload.stage,
            payload.irrigation_method,
        )
    except ValueError as exc:
        raise _http(exc)


@router.get("/cycles")
def list_cycles(farmer_id: int = Query(...), include_archived: bool = False) -> dict[str, Any]:
    service = get_service()
    _farmer(service, farmer_id)
    cycles = service.list_cycles(farmer_id, include_archived=include_archived)
    fields = service.list_fields(farmer_id)
    return {"crops": [intelligence.cycle_summary(c, fields) for c in cycles]}


@router.get("/cycles/{cycle_id}")
async def get_cycle(cycle_id: int, farmer_id: int | None = None, lang: str = "en") -> dict[str, Any]:
    service = get_service()
    _cycle(service, cycle_id, farmer_id)
    detail = await intelligence.cycle_detail(service, cycle_id, _lang(lang))
    if not detail:
        raise HTTPException(status_code=404, detail="Crop not found.")
    return detail


@router.get("/cycles/{cycle_id}/advice")
async def cycle_advice(cycle_id: int, farmer_id: int | None = None, lang: str = "en", refresh: bool = False) -> dict[str, Any]:
    service = get_service()
    _cycle(service, cycle_id, farmer_id)
    result = await intelligence.generate_ai_advice(service, cycle_id, _lang(lang), refresh=refresh)
    if not result:
        raise HTTPException(status_code=404, detail="Crop not found.")
    tasks: list[dict[str, Any]] = []
    if result.get("mode") == "live_ai" and isinstance(result.get("advice") or [], list):
        tasks = await notifications.tasks_for_advice(service, service.get_cycle(cycle_id), _lang(lang),
                                                     result["advice"])
    return {**result, "tasks_created": tasks}


@router.patch("/cycles/{cycle_id}")
def update_cycle(cycle_id: int, payload: CyclePatch, farmer_id: int | None = None) -> dict[str, Any]:
    service = get_service()
    _cycle(service, cycle_id, farmer_id)
    changes = payload.model_dump(exclude_none=True)
    if "sowing_date" in changes:
        if changes["sowing_date"] > date.today():
            raise HTTPException(status_code=400, detail="Sowing date cannot be in the future.")
        changes["sowing_date"] = changes["sowing_date"].isoformat()
    try:
        return service.update_cycle(cycle_id, **changes)
    except ValueError as exc:
        raise _http(exc)


@router.post("/cycles/{cycle_id}/stage")
def update_stage(cycle_id: int, payload: StageIn, farmer_id: int | None = None) -> dict[str, Any]:
    service = get_service()
    _cycle(service, cycle_id, farmer_id)
    try:
        return service.update_stage(cycle_id, payload.stage, source="manual", note=payload.note,
                                    observed_at=payload.observed_at.isoformat() if payload.observed_at else None)
    except ValueError as exc:
        raise _http(exc)


@router.get("/cycles/{cycle_id}/history")
def stage_history(cycle_id: int, farmer_id: int | None = None) -> dict[str, Any]:
    service = get_service()
    _cycle(service, cycle_id, farmer_id)
    return {"history": service.stage_history(cycle_id)}


@router.post("/cycles/{cycle_id}/archive")
def archive_cycle(cycle_id: int, farmer_id: int | None = None) -> dict[str, Any]:
    service = get_service()
    _cycle(service, cycle_id, farmer_id)
    try:
        return service.archive_cycle(cycle_id)
    except ValueError as exc:
        raise _http(exc)


# ---------------- soil / observations ----------------

@router.post("/soil")
def add_soil(payload: SoilIn) -> dict[str, Any]:
    try:
        return get_service().add_soil_record(
            payload.field_id, payload.soil_type, payload.ph, payload.organic_carbon,
            payload.nitrogen, payload.phosphorus, payload.potassium, payload.source,
            payload.verification_status,
            payload.measured_at.isoformat() if payload.measured_at else None,
        )
    except ValueError as exc:
        raise _http(exc)


@router.get("/soil")
def list_soil(field_id: int = Query(...)) -> dict[str, Any]:
    service = get_service()
    _field(service, field_id)
    return {"records": service.list_soil_records(field_id)}


@router.post("/observations")
def add_observation(payload: ObservationIn) -> dict[str, Any]:
    service = get_service()
    _farmer(service, payload.farmer_id)
    cycle = _cycle(service, payload.cycle_id, payload.farmer_id) if payload.cycle_id else None
    if payload.field_id is not None:
        _field(service, payload.field_id, payload.farmer_id)
    elif cycle is not None:
        payload.field_id = cycle["field_id"]
    try:
        observation = service.add_observation(
            payload.farmer_id, payload.field_id, payload.cycle_id, payload.kind,
            payload.note, None, None, None, _lang(payload.language),
        )
    except ValueError as exc:
        raise _http(exc)
    result: dict[str, Any] = {"observation": observation, "recommendation": None}
    if cycle:
        rec = intelligence.observation_recommendation(cycle, payload.kind, payload.note, None)
        service.save_recommendation(payload.farmer_id, cycle["field_id"], cycle["id"], rec,
                                    f"obs:{observation['id']}")
        notifications.notify_observation(service, cycle, payload.kind, observation["id"],
                                         rec["source_urls"], rec["confidence"])
        result["recommendation"] = rec
    return result


@router.get("/observations")
def list_observations(farmer_id: int = Query(...)) -> dict[str, Any]:
    service = get_service()
    _farmer(service, farmer_id)
    return {"observations": service.list_observations(farmer_id)}


@router.post("/observations/photo")
async def add_photo_observation(
    farmer_id: int = Form(...),
    cycle_id: int | None = Form(None),
    kind: str = Form("image"),
    note: str | None = Form(None),
    lang: str = Form("en"),
    image: UploadFile = File(...),
) -> dict[str, Any]:
    service = get_service()
    _farmer(service, farmer_id)
    cycle = _cycle(service, cycle_id, farmer_id) if cycle_id else None
    content_type = (image.content_type or "").lower()
    suffix = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}.get(content_type)
    if suffix is None:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG or WebP images are accepted.")
    data = await image.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty image.")
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image must be 5 MB or smaller.")
    folder = Path(ROOT_DIR) / "backend" / "data" / "observations"
    folder.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{suffix}"
    (folder / filename).write_bytes(data)
    limitations = ("Photo stored for reference. No automated diagnosis was performed; "
                   "show it to your KVK before any treatment.")
    observation = service.add_observation(
        farmer_id, cycle["field_id"] if cycle else None, cycle_id, kind,
        note, f"backend/data/observations/{filename}", None, limitations, _lang(lang),
    )
    result: dict[str, Any] = {"observation": observation, "recommendation": None,
                              "limitations": limitations}
    if cycle:
        rec = intelligence.observation_recommendation(cycle, kind, note, None)
        service.save_recommendation(farmer_id, cycle["field_id"], cycle_id, rec,
                                    f"obs:{observation['id']}")
        notifications.notify_observation(service, cycle, kind, observation["id"],
                                         rec["source_urls"], rec["confidence"])
        result["recommendation"] = rec
    return result


@router.get("/observations/{observation_id}/image")
def observation_image(observation_id: int, farmer_id: int = Query(...)) -> FileResponse:
    service = get_service()
    with service._conn() as conn:
        observation = db.one(conn, "SELECT * FROM observations WHERE id = ? AND farmer_id = ?",
                             (observation_id, farmer_id))
    if not observation or not observation.get("image_path"):
        raise HTTPException(status_code=404, detail="Image not found.")
    path = Path(ROOT_DIR) / observation["image_path"]
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Image file not found.")
    return FileResponse(str(path))


# ---------------- weather / intelligence / dashboard ----------------

@router.get("/locations/search")
async def locations_search(q: str = Query(..., min_length=2, max_length=80)) -> dict[str, Any]:
    try:
        items = await search_locations(q, count=5)
        return {
            "locations": [
                {
                    "name": r.get("name"),
                    "admin1": r.get("admin1"),
                    "latitude": r.get("latitude"),
                    "longitude": r.get("longitude"),
                    "label": ", ".join(p for p in (r.get("name"), r.get("admin1")) if p),
                }
                for r in items
            ]
        }
    except Exception as exc:
        return {"locations": [], "error": f"Location search unavailable: {exc}"}


@router.get("/locations/reverse")
async def locations_reverse(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180)) -> dict[str, Any]:
    return await reverse_geocode(lat, lon)


@router.get("/weather")
async def field_weather(field_id: int = Query(...), farmer_id: int | None = None,
                        refresh: bool = False) -> dict[str, Any]:
    service = get_service()
    field = _field(service, field_id, farmer_id)
    try:
        return await intelligence.field_weather(service, field, force=refresh)
    except Exception as exc:  # network/API failure must not break the page
        return {"error": f"Weather is unavailable right now: {exc}"}


@router.get("/overview")
def overview(farmer_id: int = Query(...)) -> dict[str, Any]:
    try:
        return get_service().overview(farmer_id)
    except ValueError as exc:
        raise _http(exc)


@router.get("/recommendations")
def recommendations(farmer_id: int = Query(...), cycle_id: int | None = None) -> dict[str, Any]:
    service = get_service()
    _farmer(service, farmer_id)
    if cycle_id is not None:
        _cycle(service, cycle_id, farmer_id)
    return {"recommendations": service.list_recommendations(farmer_id, cycle_id=cycle_id)}


# ---------------- chat / voice ----------------

@router.post("/chat")
async def farm_chat(payload: ChatIn) -> dict[str, Any]:
    service = get_service()
    farmer = _farmer(service, payload.farmer_id)
    return await chat.handle(service, farmer, _lang(payload.lang), payload.text)


@router.post("/voice")
async def farm_voice(
    audio: UploadFile = File(...),
    farmer_id: int = Form(...),
    lang: str = Form("en"),
) -> dict[str, Any]:
    service = get_service()
    farmer = _farmer(service, farmer_id)
    audio_bytes = await audio.read()
    stt = await transcribe_audio(
        audio_bytes=audio_bytes,
        mime_type=audio.content_type or "audio/webm",
        lang=_lang(lang),
        filename=audio.filename or "recording.webm",
    )
    if "error" in stt:
        raise HTTPException(status_code=400, detail=stt["error"])
    answer = await chat.handle(service, farmer, _lang(lang), stt["text"])
    return {"transcript": stt["text"], "stt_provider": stt.get("provider"), **answer}


# ---------------- notifications ----------------

@router.get("/notifications")
def list_notifications(farmer_id: int = Query(...), include_dismissed: bool = False) -> dict[str, Any]:
    service = get_service()
    _farmer(service, farmer_id)
    return {"notifications": notifications.list_notifications(service, farmer_id, include_dismissed)}


@router.post("/notifications/generate")
async def generate_notifications(farmer_id: int = Query(...), lang: str | None = None) -> dict[str, Any]:
    service = get_service()
    _farmer(service, farmer_id)
    if lang and lang in LANGS:
        with service._conn() as conn:
            conn.execute("UPDATE farmers SET language = ? WHERE id = ?", (lang, farmer_id))
    created: list[dict[str, Any]] = []
    for cycle in service.list_cycles(farmer_id):
        try:
            created.extend(await notifications.ensure_for_cycle(service, cycle))
        except Exception:
            continue
    return {"created": created}


@router.post("/notifications/{notification_id}")
def update_notification(notification_id: str, payload: NotificationAction) -> dict[str, Any]:
    try:
        return notifications.update_notification(get_service(), payload.farmer_id,
                                                 notification_id, payload.action, payload.minutes)
    except ValueError as exc:
        raise _http(exc)


@router.get("/notifications/history")
def notification_history(farmer_id: int = Query(...)) -> dict[str, Any]:
    service = get_service()
    _farmer(service, farmer_id)
    return {"history": notifications.history(service, farmer_id)}


@router.get("/notification-prefs")
def get_prefs(farmer_id: int = Query(...)) -> dict[str, Any]:
    service = get_service()
    _farmer(service, farmer_id)
    return notifications.get_prefs(service, farmer_id)


@router.put("/notification-prefs")
def save_prefs(payload: PrefsIn) -> dict[str, Any]:
    service = get_service()
    _farmer(service, payload.farmer_id)
    try:
        return notifications.save_prefs(service, payload.farmer_id, payload.quiet_start,
                                        payload.quiet_end, payload.enabled_categories)
    except ValueError as exc:
        raise _http(exc)
