"""Unit and API tests for RaithaMithra backend."""

from __future__ import annotations

import asyncio
from datetime import date, timedelta

from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.farm import advisor as farm_advisor
from backend.farm import service as farm_service
from backend.farm import storage as farm_storage
from backend.farm.parser import parse_heuristic
from backend.farm.planner import build_tasks
from backend.main import app
from backend.rag.store import RagStore
from backend.services.agent import FALLBACK_TEXT, FarmingAgent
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
    assert hits[0]["score"] >= get_settings().rag_confidence_threshold


def test_rag_store_embeddings_cache_loaded():
    store = RagStore()
    assert store._curated_count >= 12
    assert store.embeddings is not None
    assert store._embeddings_scope in {"curated", "full"}


def test_rag_store_scheme_pesticide_and_out_of_scope():
    store = RagStore()
    threshold = get_settings().rag_confidence_threshold

    pmfby = store.search("What is PMFBY crop insurance premium?", top_k=3)
    assert pmfby[0]["doc_id"] == "pmfby"
    assert pmfby[0]["score"] >= threshold

    kcc = store.search("Kisan Credit Card interest rate", top_k=3)
    assert kcc[0]["doc_id"] == "kcc"
    assert kcc[0]["score"] >= threshold

    pmksy = store.search("PMKSY drip irrigation subsidy", top_k=3)
    assert "pmksy" in pmksy[0]["doc_id"].lower()
    assert pmksy[0]["score"] >= threshold

    pest = store.search("What pesticide dosage should I spray for aphids?", top_k=3)
    assert pest[0]["doc_id"] in {"icar-spray-advisory", "kisan-call-centre"}
    assert pest[0]["score"] >= threshold

    kn_pmfby = store.search("ಬೆಳೆ ವಿಮೆ ಪ್ರೀಮಿಯಂ ಎಷ್ಟು?", top_k=3)
    assert kn_pmfby[0]["doc_id"] == "pmfby"
    assert kn_pmfby[0]["score"] >= threshold

    cricket = store.search("Who won the cricket match?", top_k=3)
    assert cricket[0]["score"] < threshold

    bitcoin = store.search("What is the price of Bitcoin?", top_k=3)
    assert bitcoin[0]["score"] < threshold


def test_rag_store_empty_query():
    store = RagStore()
    assert store.search("   ") == []


def test_rag_store_crop_filtering_and_no_cross_crop_leak():
    store = RagStore()
    threshold = get_settings().rag_confidence_threshold

    sugarcane = store.search("sugarcane cultivation guide", top_k=3)
    assert len(sugarcane) >= 1
    assert sugarcane[0]["score"] >= threshold
    for hit in sugarcane:
        assert "sugarcane" in hit["crops"]
        assert "paddy" not in hit["crops"]
        assert "ragi" not in hit["crops"]
        assert "tomato" not in hit["crops"]

    paddy = store.search("paddy cultivation", top_k=3)
    assert len(paddy) >= 1
    assert all("paddy" in h["crops"] for h in paddy)

    ragi = store.search("ragi cultivation", top_k=3)
    assert ragi[0]["doc_id"] == "icar-ragi-guide"
    assert all("ragi" in h["crops"] for h in ragi)

    tomato = store.search("tomato farming", top_k=3)
    assert tomato[0]["doc_id"] == "icar-tomato-guide"
    assert all("tomato" in h["crops"] for h in tomato)

    onion = store.search("onion cultivation", top_k=3)
    assert len(onion) >= 1
    assert all("onion" in h["crops"] for h in onion)


def test_mandi_sample_lookup_and_aliases():
    res_en = asyncio.run(get_mandi_price(commodity="Tomato", market="Kolar"))
    assert "error" not in res_en
    assert res_en["commodity"] == "Tomato"
    assert "Kolar" in res_en["market"]
    assert res_en["modal_price"] > 0

    res_all = asyncio.run(get_mandi_price(commodity="Tomato", market=""))
    assert "error" not in res_all
    assert len(res_all.get("markets", [])) >= 2

    res_nashik = asyncio.run(get_mandi_price(commodity="Onion", market="Nashik"))
    assert "error" not in res_nashik
    assert res_nashik["commodity"] == "Onion"
    assert "Nashik" in res_nashik["market"]

    res_mandya = asyncio.run(get_mandi_price(commodity="Paddy", market="Mandya"))
    assert "error" not in res_mandya
    assert res_mandya["commodity"] == "Paddy"
    assert "Mandya" in res_mandya["market"]

    res_mysuru = asyncio.run(get_mandi_price(commodity="Ragi", market="Mysuru"))
    assert "error" not in res_mysuru
    assert res_mysuru["commodity"] == "Ragi"
    assert "Mysuru" in res_mysuru["market"]

    res_missing_mkt = asyncio.run(get_mandi_price(commodity="Tomato", market="Hubballi", allow_sample_fallback=True))
    if "error" not in res_missing_mkt:
        assert "hubballi" in res_missing_mkt["market"].lower()

    res_kn = asyncio.run(get_mandi_price(commodity="ಟೊಮೆಟೊ", market="ಕೋಲಾರ"))
    assert res_kn["commodity"] == "Tomato"
    assert "Kolar" in res_kn["market"]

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


def test_agent_pesticide_scheme_mandi_and_fallbacks():
    agent = FarmingAgent()

    pesticide_en = asyncio.run(agent.answer("How much pesticide dosage should I spray on tomato?", lang="en"))
    assert pesticide_en["is_fallback"] is False
    assert "1800-180-1551" in pesticide_en["text"]
    assert len(pesticide_en["sources"]) >= 1

    pesticide_kn = asyncio.run(agent.answer("ಟೊಮೆಟೊ ಬೆಳೆಗೆ ಕೀಟನಾಶಕ ಪ್ರಮಾಣ ಎಷ್ಟು?", lang="kn"))
    assert pesticide_kn["is_fallback"] is False
    assert "1800-180-1551" in pesticide_kn["text"]

    scheme = asyncio.run(agent.answer("What is PMFBY crop insurance premium?", lang="en"))
    assert scheme["is_fallback"] is False
    assert len(scheme["sources"]) >= 1
    assert scheme["confidence"] >= 0.42

    mandi = asyncio.run(agent.answer("Today's tomato price in Kolar mandi?", lang="en"))
    assert mandi["is_fallback"] is False
    assert "Tomato" in mandi["text"]
    assert "Kolar" in mandi["text"]
    assert len(mandi["sources"]) >= 1

    mandi_multi = asyncio.run(agent.answer("Tomato price", lang="en"))
    assert mandi_multi["is_fallback"] is False
    assert "Tomato" in mandi_multi["text"]
    assert len(mandi_multi["sources"]) >= 1

    sugarcane_price = asyncio.run(agent.answer("Sugarcane price in mandi", lang="en"))
    assert "Paddy" not in sugarcane_price["text"]
    if sugarcane_price["is_fallback"]:
        assert "Sugarcane" in sugarcane_price["text"]
        assert sugarcane_price["sources"] == []

    sugarcane_guide = asyncio.run(agent.answer("How to grow sugarcane?", lang="en"))
    assert sugarcane_guide["is_fallback"] is False
    assert "paddy" not in sugarcane_guide["text"].lower()
    assert "ragi" not in sugarcane_guide["text"].lower()
    assert "tomato" not in sugarcane_guide["text"].lower()

    for lang in ("en", "hi", "kn", "ta"):
        oof = asyncio.run(agent.answer("Who won the cricket match?", lang=lang))
        assert oof["is_fallback"] is True
        assert oof["sources"] == []
        assert oof["confidence"] == 0.0
        assert oof["text"] == FALLBACK_TEXT[lang]

    empty = asyncio.run(agent.answer("   ", lang="kn"))
    assert empty["is_fallback"] is True
    assert empty["text"] == FALLBACK_TEXT["kn"]


def test_fastapi_routes():
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        data = health.json()
        assert data["ok"] is True
        assert data["rag_docs"] >= 12
        assert data["rag_embeddings_ready"] is True

        mandi = client.get("/api/mandi?market=Kolar")
        assert mandi.status_code == 200
        assert len(mandi.json()["items"]) == 3

        index_resp = client.get("/")
        assert index_resp.status_code == 200
        assert "RaithaMithra" in index_resp.text

        ask_resp = client.post("/api/ask", json={"question": "PM-KISAN amount?", "lang": "en"})
        assert ask_resp.status_code == 200
        body = ask_resp.json()
        assert body["is_fallback"] is False
        assert len(body["sources"]) >= 1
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


def test_farm_sowing_today_is_tracked_and_reanchors_plan():
    farmer_id = "pytest-farm-sowing"
    farm_storage.clear_farm(farmer_id)
    try:
        with TestClient(app) as client:
            created = client.post(
                "/api/farm/plan",
                json={
                    "text": "I want to grow potato on 2 acres in Kolar today",
                    "lang": "en",
                    "farmer_id": farmer_id,
                },
            ).json()
            sowing = next(task for task in created["tasks"] if task["kind"] == "sowing")
            assert sowing["due_date"] == date.today().isoformat()

            done = client.post(
                f"/api/farm/tasks/{sowing['id']}/complete",
                json={"farmer_id": farmer_id, "lang": "en"},
            ).json()
            assert done["plot"]["stage"] == "growing"
            assert done["plot"]["sowing_date"] == date.today().isoformat()
            assert done.get("just_sown") is True
            assert done["notice"]

            pending = [task for task in done["tasks"] if task["status"] == "pending"]
            assert not any(task["kind"] == "sowing" for task in pending)
            watering = [task for task in pending if task["kind"] == "watering"]
            assert watering
            assert watering[0]["due_date"] > date.today().isoformat()
    finally:
        farm_storage.clear_farm(farmer_id)


def test_farm_task_postpone_moves_due_date():
    farmer_id = "pytest-farm-postpone"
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
            ).json()
            task = created["next_task"]
            before = task["due_date"]

            moved = client.post(
                f"/api/farm/tasks/{task['id']}/postpone",
                json={"farmer_id": farmer_id, "lang": "en"},
            )
            assert moved.status_code == 200
            body = moved.json()
            after = next(item for item in body["tasks"] if item["id"] == task["id"])["due_date"]
            assert after > before
            assert body["summary"]
            assert body["progress"]["done"] == 0
    finally:
        farm_storage.clear_farm(farmer_id)


def test_farm_general_crop_questions_get_plot_context():
    farmer_id = "pytest-farm-chat"
    farm_storage.clear_farm(farmer_id)
    try:
        with TestClient(app) as client:
            client.post(
                "/api/farm/plan",
                json={
                    "text": "I want to grow potato on 2 acres in Kolar",
                    "lang": "en",
                    "farmer_id": farmer_id,
                },
            )
        question = "How do I control pests in my potato?"
        assert farm_advisor.detect_topic(question) is None
        assert asyncio.run(
            farm_advisor.answer_farm_question(question=question, farmer_id=farmer_id)
        ) is None

        enriched = farm_advisor.enrich_with_plot(question, farmer_id, "en")
        assert "Potato" in enriched
        assert "Kolar" in enriched
        assert "2 acres" in enriched
        assert enriched.endswith(question)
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
