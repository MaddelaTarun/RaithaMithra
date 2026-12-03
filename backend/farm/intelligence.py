"""Deterministic Farm Intelligence: weather-aware, stage-aware, soil-aware advisory.

Rules never invent fertilizer doses or pesticide products. When evidence is
insufficient the recommendation is an inspection or a KVK referral.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from typing import Any

from backend.farm import catalog, db
from backend.farm.service import FarmService, now_iso
from backend.tools.weather import get_weather_at, get_weather_forecast

WEATHER_TTL_SECONDS = 30 * 60
KVK_SOURCE = {"title": "KVK / ICAR farm advisory", "url": "https://kvk.icar.gov.in/"}
SOIL_SOURCE = {"title": "Soil Health Card portal", "url": "https://soilhealth.dac.gov.in/"}
KCC_SOURCE = {"title": "Kisan Call Centre 1800-180-1551", "url": "https://dackkms.gov.in/"}
_rag = None


def set_rag(store: Any) -> None:
    global _rag
    _rag = store


def _rag_source(query: str) -> dict[str, str] | None:
    if _rag is None:
        return None
    try:
        hits = _rag.search(query, top_k=1)
    except Exception:
        return None
    if not hits or hits[0].get("score", 0) < 0.42:
        return None
    hit = hits[0]
    return {"title": hit.get("title") or "Official farm guide", "url": hit.get("url") or ""}


def days_after_sowing(cycle: dict[str, Any], on: date | None = None) -> int:
    start = date.fromisoformat(cycle["sowing_date"])
    return max(0, ((on or date.today()) - start).days)


def _source_urls(*items: dict[str, str] | None) -> list[str]:
    seen: list[str] = []
    for item in items:
        if item and item.get("url") and item["url"] not in seen:
            seen.append(item["url"])
    return seen


def weather_context(weather: dict[str, Any]) -> dict[str, Any] | None:
    if not weather or weather.get("error"):
        return None
    daily = weather.get("daily") or []
    near = daily[:2]
    horizon = daily[:7]
    total_rain = round(sum(float(d.get("precipitation_mm") or 0) for d in near), 1)
    max_prob = max([int(d.get("precip_prob_pct") or 0) for d in horizon] or [0])
    max_temp = max([float(d.get("temp_max_c") or 0) for d in horizon] or [0])
    max_wind = max([float(d.get("wind_max_kmh") or 0) for d in horizon] or [0])
    return {
        "location": weather.get("location"),
        "rain_next_2_days_mm": total_rain,
        "max_rain_probability_pct": max_prob,
        "max_temp_c": max_temp,
        "max_wind_kmh": max_wind,
        "today": daily[0].get("condition") if daily else None,
    }


def _recommendation(cycle: dict[str, Any], category: str, title: str, action: str, reason: str,
                    confidence: float, requires_confirmation: bool, sources: list[dict[str, str] | None],
                    weather: dict[str, Any] | None, valid_days: int = 3) -> dict[str, Any]:
    ctx = weather_context(weather) if weather else None
    return {
        "category": category,
        "title": title,
        "action": action,
        "reason": reason,
        "stage": cycle.get("stage"),
        "weather_context": json.dumps(ctx) if ctx else None,
        "source_urls": _source_urls(*sources),
        "confidence": round(confidence, 2),
        "valid_until": (date.today() + timedelta(days=valid_days)).isoformat(),
        "requires_confirmation": requires_confirmation,
    }


def recommendations_for_cycle(cycle: dict[str, Any], weather: dict[str, Any] | None,
                              soil_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build daily deterministic recommendations for one crop cycle."""
    stage = cycle.get("stage") or "sowing"
    crop_key = cycle.get("crop_key")
    label = catalog.stage_label(stage, crop_key)
    crop_name = cycle.get("crop_name") or "crop"
    crop = catalog.find_crop(crop_key or crop_name)
    crop_source = {"title": crop["source_title"], "url": crop["source_url"]} if crop else KVK_SOURCE
    rag = _rag_source(f"{crop_name} {stage} management irrigation pest disease")
    recs: list[dict[str, Any]] = []
    ctx = weather_context(weather)

    if stage in {"sowing", "germination", "seedling_establishment", "land_preparation"}:
        recs.append(_recommendation(
            cycle, "inspection", f"Check {crop_name} establishment",
            "Walk the field and check germination, plant stand and gap filling.",
            f"Crops at the {label} stage are sensitive to establishment problems.",
            0.82, False, [crop_source, rag], weather, 7,
        ))
    elif stage in {"vegetative_growth"}:
        recs.append(_recommendation(
            cycle, "inspection", f"Inspect {crop_name} growth",
            "Check leaf colour, weed pressure and soil moisture across the field.",
            f"The crop is in {label}; early stress is easier to correct.",
            0.8, False, [crop_source, rag], weather, 7,
        ))
    elif stage in {"flowering", "fruiting"}:
        recs.append(_recommendation(
            cycle, "pest_disease_monitoring", f"Monitor {crop_name} at {label}",
            "Inspect flowers and fruits for pests or disease. Photograph anything unusual and ask KVK before any spray.",
            f"{label} is a critical stage where pest and disease pressure can reduce yield.",
            0.78, True, [crop_source, rag, KCC_SOURCE], weather, 3,
        ))
    elif stage in {"maturity"}:
        recs.append(_recommendation(
            cycle, "harvest_preparation", f"Prepare to harvest {crop_name}",
            "Check maturity indicators, arrange labour/crates and plan the harvest window.",
            f"The crop has reached {label}. Confirm maturity in the field before harvesting.",
            0.8, True, [crop_source], weather, 7,
        ))
    elif stage in {"harvesting"}:
        recs.append(_recommendation(
            cycle, "harvest_preparation", f"Harvest {crop_name} on time",
            "Harvest in the cool part of the day and keep produce shaded after picking.",
            f"The crop is at {label}; delayed harvest can reduce quality.",
            0.8, True, [crop_source], weather, 5,
        ))

    if ctx:
        if ctx["rain_next_2_days_mm"] >= 5 or ctx["max_rain_probability_pct"] >= 60:
            recs.append(_recommendation(
                cycle, "rain_precaution", f"Rain expected near {cycle.get('farm_location') or 'your farm'}",
                "Delay irrigation and spraying, and check field drainage before the rain.",
                f"Forecast: about {ctx['rain_next_2_days_mm']} mm rain with up to "
                f"{ctx['max_rain_probability_pct']}% probability in the next two days.",
                0.9, False, [SOIL_SOURCE, {"title": "Open-Meteo forecast", "url": "https://open-meteo.com/"}],
                weather, 2,
            ))
        elif ctx["max_temp_c"] >= 30 and ctx["max_rain_probability_pct"] < 40:
            recs.append(_recommendation(
                cycle, "irrigation", f"Irrigation check for {crop_name}",
                "Check soil moisture 5-10 cm deep; irrigate only if the soil is dry.",
                f"Warm, mostly dry weather ({round(ctx['max_temp_c'])}°C max, "
                f"{ctx['max_rain_probability_pct']}% rain chance) can increase water demand.",
                0.76, True, [crop_source, {"title": "Open-Meteo forecast", "url": "https://open-meteo.com/"}],
                weather, 2,
            ))
        if ctx["max_wind_kmh"] >= 18:
            recs.append(_recommendation(
                cycle, "rain_precaution", "Avoid spraying in high wind",
                "Do not spray while winds are strong. Wait for a calm, dry morning.",
                f"Forecast wind up to {round(ctx['max_wind_kmh'])} km/h can cause spray drift.",
                0.88, False, [{"title": "ICAR spray advisory", "url": "https://icar.org.in/"},
                              {"title": "Open-Meteo forecast", "url": "https://open-meteo.com/"}],
                weather, 2,
            ))

    verified = [r for r in soil_records if r.get("verification_status") == "verified_lab"]
    latest_verified = verified[0] if verified else None
    needs_test = latest_verified is None
    stale = False
    if latest_verified:
        measured = latest_verified.get("measured_at") or latest_verified.get("created_at") or ""
        try:
            stale = (date.today() - date.fromisoformat(measured[:10])).days > 3 * 365
        except ValueError:
            stale = False
        needs_test = stale or latest_verified.get("ph") is None
    if needs_test:
        reason = "No verified lab soil test is on record."
        if latest_verified and stale:
            reason = "The last verified lab soil test is more than three years old."
        elif latest_verified:
            reason = "The verified soil record is missing pH, so nutrient advice cannot be grounded."
        recs.append(_recommendation(
            cycle, "soil_testing", f"Soil test for {cycle.get('field_name') or 'this field'}",
            "Collect a representative soil sample and get pH, organic carbon and N-P-K tested at a Soil Testing Lab or KVK.",
            reason + " Farmer-reported or estimated soil data is kept separate and is not treated as lab-verified.",
            0.72, True, [SOIL_SOURCE, KVK_SOURCE], weather, 30,
        ))

    window = harvest_window(cycle)
    if window:
        start = date.fromisoformat(window["start"])
        remaining = (start - date.today()).days
        if 0 <= remaining <= 21:
            recs.append(_recommendation(
                cycle, "harvest_preparation", f"Harvest window approaching for {crop_name}",
                "Inspect crop maturity and book labour, transport and market before harvest.",
                f"Expected harvest window starts {window['start']} based on the crop guide; "
                "field maturity checks still decide the actual date.",
                0.7, True, [crop_source], weather, 7,
            ))
    return recs


async def field_weather(service: FarmService, field: dict[str, Any],
                        force: bool = False) -> dict[str, Any]:
    """Field weather with a timestamped 30-minute SQLite cache."""
    field_id = field["id"]
    if not force:
        cutoff = (datetime.now(timezone.utc) - timedelta(seconds=WEATHER_TTL_SECONDS)).isoformat(timespec="seconds")
        with service._conn() as conn:
            cached = db.one(
                conn,
                "SELECT * FROM weather_records WHERE field_id = ? AND fetched_at >= ?"
                " ORDER BY fetched_at DESC LIMIT 1",
                (field_id, cutoff),
            )
        if cached:
            payload = json.loads(cached["payload"])
            payload["cached"] = True
            payload["fetched_at"] = cached["fetched_at"]
            return payload

    farm = _farm_for_field(service, field)
    label = field.get("name") or farm.get("name") or "Farm"
    if farm.get("latitude") is not None and farm.get("longitude") is not None:
        weather = await get_weather_at(float(farm["latitude"]), float(farm["longitude"]), label)
    elif farm.get("location_name"):
        weather = await get_weather_forecast(farm["location_name"], days=7)
        if not weather.get("error"):
            weather["location"] = f"{label} ({weather.get('location')})"
    else:
        return {"error": "Add a farm location or GPS coordinates to get field weather."}
    if weather.get("error"):
        return weather

    with service._conn() as conn:
        conn.execute(
            "INSERT INTO weather_records (field_id, payload, source, fetched_at) VALUES (?, ?, ?, ?)",
            (field_id, json.dumps(weather), (weather.get("source") or {}).get("title"), now_iso()),
        )
    return weather


def _farm_for_field(service: FarmService, field: dict[str, Any]) -> dict[str, Any]:
    with service._conn() as conn:
        return db.one(conn, "SELECT * FROM farms WHERE id = ?", (field["farm_id"],)) or {}


def harvest_window(cycle: dict[str, Any]) -> dict[str, str] | None:
    try:
        sowing = date.fromisoformat(cycle["sowing_date"])
    except (KeyError, ValueError):
        return None
    return catalog.harvest_window(sowing, cycle.get("crop_key") or cycle.get("crop_name"))


def cycle_summary(cycle: dict[str, Any], fields: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    field = next((f for f in (fields or []) if f["id"] == cycle.get("field_id")), None)
    days = days_after_sowing(cycle)
    stage = cycle.get("stage") or "sowing"
    expected = catalog.expected_stage(days, cycle.get("crop_key"))
    window = harvest_window(cycle)
    activities: list[dict[str, Any]] = []
    if window:
        activities.append({
            "date": window["start"],
            "title": f"Expected harvest window opens for {cycle['crop_name']}",
            "type": "harvest",
            "crop_id": cycle["id"],
        })
    crops = catalog.find_crop(cycle.get("crop_key") or cycle.get("crop_name") or "")
    if crops:
        upcoming = next(
            (s for s in crops["stages"]
             if s.get("start_day", 0) > days and s["key"] not in {"harvesting", "post_harvest"}),
            None,
        )
        if upcoming:
            activities.append({
                "date": (date.fromisoformat(cycle["sowing_date"]) + timedelta(days=upcoming["start_day"])).isoformat(),
                "title": f"Expected {upcoming['label']} window for {cycle['crop_name']}",
                "type": "stage_window",
                "crop_id": cycle["id"],
            })
    return {
        "crop": cycle,
        "field": field,
        "days_after_sowing": days,
        "stage": stage,
        "stage_label": catalog.stage_label(stage, cycle.get("crop_key")),
        "next_stage": catalog.next_stage(stage, cycle.get("crop_key")),
        "expected_stage_window": (
            {"key": expected["key"], "label": expected["label"],
             "note": "Suggested by elapsed days only. The saved stage is not changed automatically."}
            if expected else None
        ),
        "harvest_window": window,
        "upcoming_activities": activities,
    }


async def cycle_detail(service: FarmService, cycle_id: int, lang: str = "en") -> dict[str, Any] | None:
    cycle = service.get_cycle(cycle_id)
    if not cycle:
        return None
    fields = service.list_fields(cycle["farmer_id"])
    summary = cycle_summary(cycle, fields)
    field = next((f for f in fields if f["id"] == cycle["field_id"]), None) or {
        "id": cycle["field_id"], "farm_id": cycle["farm_id"], "name": cycle["field_name"],
        "area": cycle.get("field_area"), "area_unit": cycle.get("field_area_unit"),
        "soil_type": cycle.get("soil_type"), "irrigation_method": cycle.get("field_irrigation"),
    }
    weather = await field_weather(service, field)
    soil_records = service.list_soil_records(cycle["field_id"])
    recs = recommendations_for_cycle(cycle, weather, soil_records)
    for index, rec in enumerate(recs):
        key = f"cycle:{cycle_id}:{rec['category']}:{date.today().isoformat()}:{index}"
        service.save_recommendation(cycle["farmer_id"], cycle["field_id"], cycle_id, rec, key)
    return {
        **summary,
        "weather": weather,
        "soil": {
            "field_type": field.get("soil_type"),
            "records": soil_records,
            "verified_lab_available": any(r.get("verification_status") == "verified_lab" for r in soil_records),
            "note": "Estimated or farmer-reported soil values are shown separately and are not lab-verified.",
        },
        "recommendations": service.list_recommendations(cycle["farmer_id"], cycle_id=cycle_id),
        "timeline": service.stage_history(cycle_id),
        "observations": _observations_for(service, cycle_id),
        "language": lang,
    }


def _observations_for(service: FarmService, cycle_id: int) -> list[dict[str, Any]]:
    with service._conn() as conn:
        return db.rows(
            conn,
            "SELECT * FROM observations WHERE cycle_id = ? ORDER BY created_at DESC LIMIT 20",
            (cycle_id,),
        )


def observation_recommendation(cycle: dict[str, Any], kind: str, note: str | None,
                               weather: dict[str, Any] | None) -> dict[str, Any]:
    crop_name = cycle.get("crop_name") or "crop"
    crop = catalog.find_crop(cycle.get("crop_key") or crop_name)
    crop_source = {"title": crop["source_title"], "url": crop["source_url"]} if crop else KVK_SOURCE
    rag = _rag_source(f"{crop_name} {kind} symptom management")
    text = (note or "").lower()
    if kind in {"pest", "disease", "damage"} or any(w in text for w in ("pest", "insect", "disease", "worm", "borer")):
        return _recommendation(
            cycle, "pest_disease_monitoring", f"Inspect and identify the problem in {crop_name}",
            "Take clear photos of the affected plants, note the spread, and contact your KVK or Kisan Call Centre 1800-180-1551 before any chemical use.",
            "A farmer-reported pest or disease symptom is not a confirmed diagnosis. No pesticide product or dose can be recommended without a verified diagnosis and label instructions.",
            0.5, True, [crop_source, KVK_SOURCE, KCC_SOURCE, rag], weather, 2,
        )
    if kind in {"yellow_leaves", "leaf_discoloration"} or any(w in text for w in ("yellow", "पीला", "ಹಳದಿ", "மஞ்சள்")):
        return _recommendation(
            cycle, "inspection", f"Check yellowing in {crop_name}",
            "Check soil moisture, drainage and the underside of leaves. Show fresh leaf samples to your KVK before applying any fertilizer or micronutrient.",
            "Yellow leaves can have several causes (water stress, nutrient deficiency or disease). A field inspection is needed before any input is recommended.",
            0.55, True, [crop_source, SOIL_SOURCE, KVK_SOURCE, rag], weather, 3,
        )
    if kind in {"soil_moisture", "irrigation"}:
        return _recommendation(
            cycle, "irrigation", f"Soil moisture follow-up for {crop_name}",
            "Check moisture 5-10 cm below the surface in several spots before the next irrigation.",
            "Irrigation timing depends on actual soil moisture, not only on the crop calendar.",
            0.72, True, [crop_source, {"title": "Open-Meteo forecast", "url": "https://open-meteo.com/"}],
            weather, 2,
        )
    if kind in {"flowering", "fruiting"}:
        return _recommendation(
            cycle, "inspection", f"{kind.title()} recorded for {crop_name}",
            "Confirm the growth stage in the field and update the crop stage after checking.",
            "Stage updates are kept manual or voice-confirmed; elapsed days alone do not change the saved stage.",
            0.85, True, [crop_source], weather, 7,
        )
    return _recommendation(
        cycle, "inspection", f"Observation recorded for {crop_name}",
        "Continue monitoring the crop and add another voice or text observation if the problem spreads.",
        "The observation has been saved for the farm record.",
        0.7, False, [crop_source], weather, 7,
    )


LANG_NAMES = {"en": "English", "hi": "Hindi", "kn": "Kannada", "ta": "Tamil"}
_ADVICE_CACHE: dict[tuple[int, str], dict[str, Any]] = {}
_LAST_GOOD_ADVICE: dict[int, dict[str, Any]] = {}


def _soil_assessment(soil_records: list[dict[str, Any]]) -> dict[str, Any]:
    verified = [r for r in soil_records if r.get("verification_status") == "verified_lab"]
    reported = [r for r in soil_records if r.get("verification_status") == "farmer_reported"]
    estimated = [r for r in soil_records if r.get("verification_status") == "estimated_geospatial"]
    if verified:
        note = "Verified Soil Health Card / lab results on record."
    elif reported:
        note = "Farmer-reported soil values only (not lab-verified)."
    elif estimated:
        note = "Estimated geospatial soil data only (not lab-verified)."
    else:
        note = "No verified soil records on file. Actual soil quality cannot be determined without a Soil Health Card or lab test."
    return {
        "verified_lab_available": bool(verified),
        "farmer_reported_available": bool(reported),
        "estimated_available": bool(estimated),
        "status_note": note,
        "latest_verified": verified[0] if verified else None,
        "records": soil_records[:3],
    }


async def generate_ai_advice(service: FarmService, cycle_id: int, lang: str = "en",
                             refresh: bool = False) -> dict[str, Any] | None:
    """Generate real AI crop advice using Gemini + RAG + weather + soil + observations.

    Never presents fallback advisories as live AI analysis.
    """
    cycle = service.get_cycle(cycle_id)
    if not cycle:
        return None
    fields = service.list_fields(cycle["farmer_id"])
    field = next((f for f in fields if f["id"] == cycle["field_id"]), None) or {
        "id": cycle["field_id"], "farm_id": cycle["farm_id"], "name": cycle["field_name"],
        "soil_type": cycle.get("soil_type"),
    }
    weather = await field_weather(service, field, force=refresh)
    soil_records = service.list_soil_records(cycle["field_id"])
    soil_info = _soil_assessment(soil_records)
    observations = _observations_for(service, cycle_id)
    days = days_after_sowing(cycle)
    rag_hits = _rag.search(f"{cycle['crop_name']} {cycle.get('stage')} care irrigation pest", top_k=2) if _rag else []

    fingerprint = json.dumps({
        "stage": cycle.get("stage"),
        "sowing_date": cycle.get("sowing_date"),
        "location": cycle.get("farm_location"),
        "lat": cycle.get("latitude"),
        "lon": cycle.get("longitude"),
        "weather_at": weather.get("fetched_at") if not weather.get("error") else "err",
        "soil_id": soil_records[0]["id"] if soil_records else None,
        "obs_id": observations[0]["id"] if observations else None,
    }, sort_keys=True)

    cache_key = (cycle_id, lang)
    if not refresh and cache_key in _ADVICE_CACHE and _ADVICE_CACHE[cache_key].get("_fp") == fingerprint:
        cached = dict(_ADVICE_CACHE[cache_key])
        cached.pop("_fp", None)
        return cached

    data_sources = []
    if not weather.get("error"):
        data_sources.append(f"Open-Meteo ({weather.get('fetched_at') or 'live'})")
    if soil_info["verified_lab_available"]:
        data_sources.append("Verified Soil Health Card / Lab")
    elif soil_records:
        data_sources.append("Unverified / Estimated Soil Record")
    else:
        data_sources.append("Soil quality: Unknown")
    if rag_hits:
        data_sources.extend([h.get("title") or "ICAR/KVK Guide" for h in rag_hits])

    fallback_recs = recommendations_for_cycle(cycle, None if weather.get("error") else weather, soil_records)[:3]
    for rec in fallback_recs:
        rec.setdefault("what", rec.get("action"))
        rec.setdefault("why", rec.get("reason"))
        rec.setdefault("how", "Check field conditions directly and follow local KVK guidance.")
        rec.setdefault("when", "Before the next irrigation or rainfall window.")
        rec.setdefault("avoid", "Do not apply unverified chemical sprays or fertilizer doses.")

    analyzed_at = now_iso()
    from backend.config import get_settings
    settings = get_settings()
    if not settings.gemini_api_key:
        return {
            "mode": "fallback_advisory",
            "ai_error": "GEMINI_API_KEY is not configured.",
            "analyzed_at": analyzed_at,
            "data_sources": data_sources,
            "soil_assessment": soil_info,
            "advice": fallback_recs,
        }

    context_payload = {
        "crop": cycle["crop_name"],
        "variety": cycle.get("variety"),
        "area": cycle.get("area"),
        "area_unit": cycle.get("area_unit"),
        "sowing_date": cycle["sowing_date"],
        "days_after_sowing": days,
        "farmer_confirmed_stage": cycle.get("stage"),
        "location": cycle.get("farm_location"),
        "coordinates": {"latitude": cycle.get("latitude"), "longitude": cycle.get("longitude")},
        "weather": weather if not weather.get("error") else {"error": weather.get("error")},
        "soil_assessment": soil_info,
        "recent_observations": [{"kind": o["kind"], "note": o.get("note"), "created_at": o.get("created_at")} for o in observations[:3]],
        "trusted_sources": [{"title": h.get("title"), "url": h.get("url"), "snippet": (h.get("text") or "")[:300]} for h in rag_hits],
    }
    target_language = LANG_NAMES.get(lang, "English")
    prompt = (
        f"You are an expert agronomist advising an Indian farmer. Respond ONLY in {target_language}.\n"
        "Analyze the EXACT JSON farm context below (coordinates, current temperature, humidity, wind, 7-day rainfall forecast, "
        "soil verification status, crop stage, days after sowing, observations, and trusted agricultural snippets).\n"
        "Strict rules:\n"
        "1. Be specific to this crop, stage, and today's actual weather numbers (e.g. quote temperature, rain mm, wind km/h, or verified soil pH/NPK). "
        "Do NOT give generic filler like 'inspect your crop' without tying it to a concrete weather/stage/observation signal.\n"
        "2. If soil_assessment.verified_lab_available is false, explicitly state that actual soil quality cannot be determined without a Soil Health Card/lab test, and do NOT diagnose deficiencies or prescribe fertilizer doses.\n"
        "3. Never invent pesticide names, chemical doses, or missing weather/soil values.\n"
        "4. For EACH recommendation return JSON keys: title, what (What should I do?), why (Why should I do it?), "
        "how (How should I do it?), when (When should I do it?), avoid (What should I avoid?), source_urls (list of URLs).\n"
        "Return JSON: {\"advice\": [...]}.\n"
        f"Context:\n{json.dumps(context_payload, ensure_ascii=False)}"
    )
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.gemini_api_key)
        resp = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        parsed = json.loads(resp.text or "{}")
        items = parsed.get("advice") or []
        if not isinstance(items, list) or not items:
            raise ValueError("Empty AI advice response.")
        result = {
            "mode": "live_ai",
            "model": settings.gemini_model,
            "analyzed_at": analyzed_at,
            "data_sources": data_sources,
            "soil_assessment": soil_info,
            "advice": items[:3],
        }
        _ADVICE_CACHE[cache_key] = {**result, "_fp": fingerprint}
        _LAST_GOOD_ADVICE[cycle_id] = result
        return result
    except Exception as exc:
        ai_error = f"AI service unavailable: {exc}"
        last_good = _LAST_GOOD_ADVICE.get(cycle_id)
        if last_good:
            retained = dict(last_good)
            retained["ai_error"] = ai_error
            return retained
        return {
            "mode": "fallback_advisory",
            "ai_error": ai_error,
            "analyzed_at": analyzed_at,
            "data_sources": data_sources,
            "soil_assessment": soil_info,
            "advice": fallback_recs,
        }
