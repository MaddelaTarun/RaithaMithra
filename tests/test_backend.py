"""Unit and API tests for RaithaMithra backend."""

from __future__ import annotations

import asyncio
from datetime import date, timedelta

from fastapi.testclient import TestClient

from backend.farm import advisor as farm_advisor
from backend.farm import service as farm_service
from backend.farm import storage as farm_storage
from backend.farm.parser import parse_heuristic
from backend.farm.planner import build_tasks
from backend.main import app
from backend.rag.store import RagStore
from backend.services.tts import synthesize_speech
from backend.tools.mandi import get_mandi_price, list_sample_mandi
from backend.tools.weather import _build_spray_advice


def test_rag_store_retrieves_pm_kisan():
    store = RagStore()
    assert len(store.docs) >= 12
    hits = store.search("How much money do I get in PM-KISAN?", top_k=3)
    assert len(hits) == 3
    top_text = f"{hits[0]['doc_id']} {hits[0].get('scheme_name', '')} {hits[0]['title']}".lower()
    assert "pmkisan" in top_text or "pm-kisan" in top_text
    assert hits[0]["score"] > 0


def test_rag_store_empty_query():
    store = RagStore()
    assert store.search("   ") == []


def test_mandi_sample_lookup_and_aliases():
    res_en = asyncio.run(get_mandi_price(commodity="Tomato", market="Kolar"))
    assert "error" not in res_en
    assert res_en["commodity"] == "Tomato"
    assert "Kolar" in res_en["market"]
    assert res_en["modal_price"] > 0

    res_kn = asyncio.run(get_mandi_price(commodity="ಟೊಮೆಟೊ", market="Kolar"))
    assert res_kn["commodity"] == "Tomato"

    res_hi = asyncio.run(get_mandi_price(commodity="प्याज", market="Kolar"))
    assert res_hi["commodity"] == "Onion"


def test_mandi_unknown_commodity_returns_error_dict():
    res = asyncio.run(get_mandi_price(commodity="UnicornFruit", market="Kolar"))
    assert "error" in res


def test_list_sample_mandi():
    items = list_sample_mandi(market="Kolar", limit=3)
    assert len(items) == 3


def test_spray_advice_logic():
    rainy = [
        {"date": "2026-12-03", "precipitation_mm": 8.0, "precip_prob_pct": 70, "wind_max_kmh": 10},
        {"date": "2026-12-04", "precipitation_mm": 0.0, "precip_prob_pct": 10, "wind_max_kmh": 8},
    ]
    adv = _build_spray_advice(rainy)
    assert adv["can_spray_today"] is False
    assert "2026-12-04" in adv["recommendation"]

    calm = [
        {"date": "2026-12-03", "precipitation_mm": 0.0, "precip_prob_pct": 5, "wind_max_kmh": 8},
    ]
    adv_calm = _build_spray_advice(calm)
    assert adv_calm["can_spray_today"] is True


def test_tts_empty_text():
    res = asyncio.run(synthesize_speech("", lang="en"))
    assert "error" in res


def test_fastapi_routes():
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        data = health.json()
        assert data["ok"] is True
        assert data["rag_docs"] >= 12

        mandi = client.get("/api/mandi?market=Kolar")
        assert mandi.status_code == 200
        assert len(mandi.json()["items"]) == 3

        index_resp = client.get("/")
        assert index_resp.status_code == 200
        assert "RaithaMithra" in index_resp.text

        ask_resp = client.post("/api/ask", json={"question": "PM-KISAN amount?", "lang": "en"})
        assert ask_resp.status_code == 200
        body = ask_resp.json()
        assert "text" in body and "sources" in body and "tools" in body and "timings_ms" in body


def test_farm_parser_and_planner():
    parsed = parse_heuristic("I want to grow potato on 2 acres in Kolar", date(2026, 12, 4))
    assert parsed["crop_key"] == "potato"
    assert parsed["area_acres"] == 2.0
    assert parsed["location"] == "Kolar"

    tasks = build_tasks(
        {
            "crop": "Potato",
            "crop_key": "potato",
            "area_acres": 2,
            "location": "Kolar",
            "stage": "planning",
            "sowing_date": parsed["sowing_date"],
        },
        date(2026, 12, 4),
    )
    kinds = {task["kind"] for task in tasks}
    assert {"prepare", "sowing", "watering", "spraying", "weeding"} <= kinds
    assert tasks == sorted(tasks, key=lambda task: task["due_date"])


def test_farm_parser_multilingual():
    cases = [
        ("मैं कोलार में 2 एकड़ में आलू उगाना चाहता हूं", "hi"),
        ("ನಾನು ಕೋಲಾರದಲ್ಲಿ 2 ಎಕರೆಯಲ್ಲಿ ಆಲೂಗಡ್ಡೆ ಬೆಳೆಯಲು ಬಯಸುತ್ತೇನೆ", "kn"),
        ("நான் கோலாரில் 2 ஏக்கரில் உருளைக்கிழங்கு பயிரிட விரும்புகிறேன்", "ta"),
    ]
    for text, lang in cases:
        parsed = parse_heuristic(text, date(2026, 12, 4))
        assert parsed["crop_key"] == "potato", lang
        assert parsed["area_acres"] == 2.0, lang
        assert parsed["location"] == "Kolar", lang


def test_farm_api_lifecycle():
    farmer_id = "pytest-farm-lifecycle"
    farm_storage.clear_farm(farmer_id)
    try:
        with TestClient(app) as client:
            created = client.post(
                "/api/farm/plan",
                json={
                    "text": "I want to grow potato on 2 acres in Kolar",
                    "lang": "en",
                    "farmer_id": farmer_id,
                },
            )
            assert created.status_code == 200
            body = created.json()
            assert body["ok"] is True
            assert body["plot"]["crop_key"] == "potato"
            assert body["tasks"]
            assert body["next_task"]["kind"] in {"prepare", "sowing", "watering", "spraying", "weeding"}

            fetched = client.get("/api/farm", params={"farmer_id": farmer_id, "lang": "en"})
            assert fetched.status_code == 200
            assert fetched.json()["plot"]["crop_key"] == "potato"

            task_id = body["next_task"]["id"]
            done = client.post(
                f"/api/farm/tasks/{task_id}/complete",
                json={"farmer_id": farmer_id, "lang": "en"},
            )
            assert done.status_code == 200
            assert done.json()["progress"]["done"] == 1
    finally:
        farm_storage.clear_farm(farmer_id)


def test_farm_advisor_uses_registered_plot(monkeypatch):
    farmer_id = "pytest-farm-advisor"
    farm_storage.clear_farm(farmer_id)

    async def fake_weather(location: str):
        return {
            "current": {"temperature_c": 24.0, "condition": "Cloudy"},
            "daily": [
                {
                    "date": date.today().isoformat(),
                    "precipitation_mm": 7.0,
                    "precip_prob_pct": 80,
                    "wind_max_kmh": 8,
                }
            ],
            "source": {
                "initial": "O",
                "title": f"Open-Meteo — {location} forecast",
                "domain": "open-meteo.com",
                "url": "https://open-meteo.com/",
                "tagKey": "sourceWeather",
            },
        }

    monkeypatch.setattr(farm_advisor, "get_weather_forecast", fake_weather)
    try:
        asyncio.run(
            farm_service.create_plan(
                "I want to grow potato on 2 acres in Kolar", "en", farmer_id
            )
        )
        answer = asyncio.run(
            farm_advisor.answer_farm_question(
                "Should I water my potato plant?", "en", farmer_id
            )
        )
        assert answer is not None
        assert answer["farm"]["topic"] == "water"
        assert "Kolar" in answer["text"]
        assert "farm_reminders" in answer["tools"]
    finally:
        farm_storage.clear_farm(farmer_id)


def test_ask_uses_registered_farm_plot(monkeypatch):
    farmer_id = "pytest-farm-ask"
    farm_storage.clear_farm(farmer_id)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    async def fake_weather(location: str):
        return {
            "current": {"temperature_c": 24.0, "condition": "Cloudy"},
            "daily": [
                {
                    "date": date.today().isoformat(),
                    "precipitation_mm": 0.0,
                    "precip_prob_pct": 10,
                    "wind_max_kmh": 8,
                },
                {
                    "date": tomorrow,
                    "precipitation_mm": 9.0,
                    "precip_prob_pct": 85,
                    "wind_max_kmh": 10,
                },
            ],
            "source": {
                "initial": "O",
                "title": f"Open-Meteo — {location} forecast",
                "domain": "open-meteo.com",
                "url": "https://open-meteo.com/",
                "tagKey": "sourceWeather",
            },
        }

    monkeypatch.setattr(farm_advisor, "get_weather_forecast", fake_weather)
    try:
        with TestClient(app) as client:
            created = client.post(
                "/api/farm/plan",
                json={
                    "text": "I want to grow potato on 2 acres in Kolar",
                    "lang": "en",
                    "farmer_id": farmer_id,
                },
            )
            assert created.status_code == 200

            answer = client.post(
                "/api/ask",
                json={
                    "question": "Should I water my potato plant?",
                    "lang": "en",
                    "farmer_id": farmer_id,
                },
            )
            assert answer.status_code == 200
            body = answer.json()
            assert body["farm"]["topic"] == "water"
            assert "Kolar" in body["text"]
            assert "rain" in body["text"].lower()
    finally:
        farm_storage.clear_farm(farmer_id)


def test_farm_advisor_does_not_hijack_without_plot():
    answer = asyncio.run(
        farm_advisor.answer_farm_question(
            "What fertilizer should I use for tomato plants?", "en", "no-such-farmer"
        )
    )
    assert answer is None
