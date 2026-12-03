"""End-to-end tests for My Farm workflows (A-M)."""

from __future__ import annotations

import json
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.farm.service import FarmService
from backend.main import app


@pytest.fixture()
def farm_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_raitha.db"
    monkeypatch.setenv("RAITHA_DB_PATH", str(db_file))
    monkeypatch.setenv("FARM_DISABLE_SCHEDULER", "1")
    with TestClient(app) as client:
        yield client, db_file


def _sample_weather(location="Kolar"):
    return {
        "location": location,
        "current": {"temperature_c": 29.0, "apparent_c": 31.0, "condition": "Partly cloudy"},
        "daily": [
            {"date": date.today().isoformat(), "temp_max_c": 32.0, "precipitation_mm": 12.0,
             "precip_prob_pct": 80, "wind_max_kmh": 20.0, "condition": "Rain"},
            {"date": (date.today() + timedelta(days=1)).isoformat(), "temp_max_c": 30.0,
             "precipitation_mm": 5.0, "precip_prob_pct": 60, "wind_max_kmh": 12.0, "condition": "Showers"},
        ],
        "source": {"title": "Open-Meteo", "url": "https://open-meteo.com/"},
    }


def test_manual_crop_registration_multiple_fields_and_persistence(farm_client):
    client, db_file = farm_client

    # A. Add farmer, farm, field, and crop manually
    farmer = client.post("/api/farm/farmers", json={
        "name": "Ramesh", "language": "kn", "location_name": "Kolar, Karnataka",
    }).json()
    farm = client.post("/api/farm/farms", json={
        "farmer_id": farmer["id"], "name": "Home Farm", "location_name": "Kolar, Karnataka",
        "latitude": 13.136, "longitude": 78.129,
    }).json()
    field1 = client.post("/api/farm/fields", json={
        "farm_id": farm["id"], "name": "North Plot", "area": 2.0, "area_unit": "acres",
        "soil_type": "Red sandy loam", "irrigation_method": "Drip",
    }).json()
    field2 = client.post("/api/farm/fields", json={
        "farm_id": farm["id"], "name": "South Plot", "area": 1.5, "area_unit": "acres",
        "irrigation_method": "Rainfed",
    }).json()

    sowing = (date.today() - timedelta(days=25)).isoformat()
    crop1 = client.post("/api/farm/cycles", json={
        "field_id": field1["id"], "crop_name": "Tomato", "variety": "Arka Rakshak",
        "area": 2.0, "area_unit": "acres", "sowing_date": sowing, "stage": "vegetative_growth",
    }).json()
    crop2 = client.post("/api/farm/cycles", json={
        "field_id": field2["id"], "crop_name": "Ragi",
        "area": 1.5, "area_unit": "acres", "sowing_date": sowing, "stage": "sowing",
    }).json()
    assert crop1["crop_name"] == "Tomato"
    assert crop2["crop_name"] == "Ragi"

    # C. Verify total cultivated area across multiple fields
    overview = client.get(f"/api/farm/overview?farmer_id={farmer['id']}").json()
    assert len(overview["crops"]) == 2
    assert len(overview["fields"]) == 2
    assert overview["total_area"]["acres"] == 3.5

    # L. Restart / re-instantiate FarmService on same DB and verify persistence
    reloaded = FarmService(str(db_file))
    assert len(reloaded.list_cycles(farmer["id"])) == 2


def test_voice_registration_and_stage_update_via_chat(farm_client):
    client, _ = farm_client
    farmer = client.post("/api/farm/farmers", json={"name": "Sita", "language": "en"}).json()

    # B. Natural language registration -> confirmation -> save
    r1 = client.post("/api/farm/chat", json={
        "farmer_id": farmer["id"], "lang": "en",
        "text": "I have planted tomatoes on two acres in Kolar. It has been 25 days since sowing.",
    }).json()
    assert "confirm" in r1["text"].lower()
    assert r1.get("saved") is not True

    r2 = client.post("/api/farm/chat", json={
        "farmer_id": farmer["id"], "lang": "en", "text": "yes",
    }).json()
    assert r2.get("data", {}).get("saved") is True

    cycles = client.get(f"/api/farm/cycles?farmer_id={farmer['id']}").json()["crops"]
    assert len(cycles) == 1
    assert cycles[0]["crop"]["crop_name"] == "Tomato"
    assert cycles[0]["days_after_sowing"] == 25

    # D. Update stage via voice/chat and verify stage history
    r3 = client.post("/api/farm/chat", json={
        "farmer_id": farmer["id"], "lang": "en", "text": "My crop has started flowering.",
    }).json()
    assert "flowering" in r3["text"].lower()
    history = client.get(f"/api/farm/cycles/{cycles[0]['crop']['id']}/history").json()["history"]
    assert [h["stage"] for h in history][-1] == "flowering"


def test_weather_soil_recommendations_and_multilingual_notifications(farm_client):
    client, _ = farm_client
    farmer = client.post("/api/farm/farmers", json={
        "name": "Murugan", "language": "ta", "location_name": "Kolar, Karnataka",
    }).json()
    farm = client.post("/api/farm/farms", json={
        "farmer_id": farmer["id"], "name": "Main Farm", "location_name": "Kolar",
        "latitude": 13.136, "longitude": 78.129,
    }).json()
    field = client.post("/api/farm/fields", json={
        "farm_id": farm["id"], "name": "East Field", "area": 1.0, "area_unit": "acres",
    }).json()
    cycle = client.post("/api/farm/cycles", json={
        "field_id": field["id"], "crop_name": "Tomato",
        "sowing_date": (date.today() - timedelta(days=30)).isoformat(), "stage": "flowering",
    }).json()

    # F. Soil verification separation
    client.post("/api/farm/soil", json={
        "field_id": field["id"], "soil_type": "Red loam", "ph": 6.5,
        "source": "Soil Health Card", "verification_status": "verified_lab",
    })
    soil_records = client.get(f"/api/farm/soil?field_id={field['id']}").json()["records"]
    assert soil_records[0]["verification_status"] == "verified_lab"

    # E & G. Weather + weather-aware recommendations (mocking Open-Meteo network call)
    with patch("backend.farm.intelligence.get_weather_at", new=AsyncMock(return_value=_sample_weather("East Field"))):
        detail = client.get(f"/api/farm/cycles/{cycle['id']}?farmer_id={farmer['id']}&lang=ta").json()
        assert detail["weather"]["current"]["temperature_c"] == 29.0
        categories = {r["category"] for r in detail["recommendations"]}
        assert "rain_precaution" in categories

        # H & I. Generate localized notifications, verify deduplication & language switch
        gen1 = client.post(f"/api/farm/notifications/generate?farmer_id={farmer['id']}").json()
        assert len(gen1["created"]) >= 1
        notifs = client.get(f"/api/farm/notifications?farmer_id={farmer['id']}").json()["notifications"]
        assert len(notifs) >= 1
        assert notifs[0]["language"] == "ta"

        # Switching language to Kannada updates existing notifications to Kannada without duplicating
        count_before = len(notifs)
        client.post(f"/api/farm/notifications/generate?farmer_id={farmer['id']}&lang=kn")
        notifs_kn = client.get(f"/api/farm/notifications?farmer_id={farmer['id']}").json()["notifications"]
        assert len(notifs_kn) == count_before
        assert all(n["language"] == "kn" for n in notifs_kn)

        # K. Mark notification completed and verify history
        nid = notifs[0]["notification_id"]
        done = client.post(f"/api/farm/notifications/{nid}", json={
            "farmer_id": farmer["id"], "action": "complete",
        }).json()
        assert done["status"] == "completed"
        hist = client.get(f"/api/farm/notifications/history?farmer_id={farmer['id']}").json()["history"]
        assert any(h["notification_id"] == nid and h["action"] == "complete" for h in hist)


def test_catalog_and_original_ui_endpoints(farm_client):
    client, _ = farm_client
    cat = client.get("/api/farm/catalog").json()
    assert len(cat["crops"]) >= 1

    # M. Original routes & My Farm UI + notification bell/bottom-bar/popup
    index = client.get("/")
    assert index.status_code == 200
    assert "myFarm" in index.text
    assert "notifBellBtn" in index.text
    assert "farmBottomNotifBar" in index.text
    assert "notifPopupBackdrop" in index.text
    assert "RaithaMithra" in index.text
    assert client.get("/api/health").status_code == 200


def test_yesterday_voice_registration_and_ai_advice_fallback(farm_client, monkeypatch):
    client, _ = farm_client
    farmer = client.post("/api/farm/farmers", json={"name": "Lakshmi", "language": "en"}).json()

    r1 = client.post("/api/farm/chat", json={
        "farmer_id": farmer["id"], "lang": "en",
        "text": "I planted one acre of tomato in Mysore yesterday.",
    }).json()
    assert "confirm" in r1["text"].lower()
    r2 = client.post("/api/farm/chat", json={"farmer_id": farmer["id"], "lang": "en", "text": "yes"}).json()
    assert r2.get("data", {}).get("saved") is True

    cycles = client.get(f"/api/farm/cycles?farmer_id={farmer['id']}").json()["crops"]
    assert cycles[0]["days_after_sowing"] == 1
    assert "mysore" in (cycles[0]["crop"].get("farm_location") or "").lower()

    # AI advice endpoint clearly marks fallback when GEMINI_API_KEY is unset
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with patch("backend.farm.intelligence.get_weather_forecast", new=AsyncMock(return_value=_sample_weather("Mysore"))):
        adv = client.get(f"/api/farm/cycles/{cycles[0]['crop']['id']}/advice?farmer_id={farmer['id']}&lang=en").json()
        assert adv["mode"] == "fallback_advisory"
        assert len(adv["advice"]) >= 1


def test_kannada_hindi_voice_registration_and_4_step_flow(farm_client):
    client, _ = farm_client
    kn_farmer = client.post("/api/farm/farmers", json={"name": "Kumar", "language": "kn"}).json()

    # Kannada sentence with ಟೊಮೇಟೊ + ಒಂದು ಎಕರೆ -> asks Q3 planting date
    r1 = client.post("/api/farm/chat", json={
        "farmer_id": kn_farmer["id"], "lang": "kn",
        "text": "ನಾನು ಒಂದು ಎಕರೆ ಜಮೀನಿನಲ್ಲಿ ಟೊಮೇಟೊ ಬೆಳೆದಿದ್ದೇನೆ.",
    }).json()
    assert r1["data"]["draft"]["crop_name"] == "Tomato"
    assert r1["data"]["draft"]["area"] == 1.0
    assert r1["intent"] == "register_crop"

    # Answer planting date ("ನಿನ್ನೆ" = yesterday) -> asks Q4 location
    r2 = client.post("/api/farm/chat", json={"farmer_id": kn_farmer["id"], "lang": "kn", "text": "ನಿನ್ನೆ"}).json()
    assert r2["data"]["draft"]["sowing_date"] is not None

    # Answer location -> confirmation
    r3 = client.post("/api/farm/chat", json={"farmer_id": kn_farmer["id"], "lang": "kn", "text": "Mysore"}).json()
    assert r3["needs_confirmation"] is True

    # Confirm -> saved
    r4 = client.post("/api/farm/chat", json={"farmer_id": kn_farmer["id"], "lang": "kn", "text": "ಹೌದು"}).json()
    assert r4["data"]["saved"] is True

    # Hindi sentence
    hi_farmer = client.post("/api/farm/farmers", json={"name": "Ram", "language": "hi"}).json()
    h1 = client.post("/api/farm/chat", json={
        "farmer_id": hi_farmer["id"], "lang": "hi",
        "text": "मैंने एक एकड़ में टमाटर लगाया है।",
    }).json()
    assert h1["data"]["draft"]["crop_name"] == "Tomato"
    assert h1["data"]["draft"]["area"] == 1.0


def test_live_ai_advice_creates_task_reminders(farm_client, monkeypatch):
    client, _ = farm_client
    farmer = client.post("/api/farm/farmers", json={"name": "Kumar", "language": "en"}).json()
    farm = client.post("/api/farm/farms", json={
        "farmer_id": farmer["id"], "name": "Task Farm", "location_name": "Kolar",
        "latitude": 13.136, "longitude": 78.129,
    }).json()
    field = client.post("/api/farm/fields", json={
        "farm_id": farm["id"], "name": "Task Field", "area": 1.0, "area_unit": "acres",
    }).json()
    cycle = client.post("/api/farm/cycles", json={
        "field_id": field["id"], "crop_name": "Tomato", "variety": "Arka Rakshak",
        "area": 1.0, "area_unit": "acres", "sowing_date": (date.today() - timedelta(days=20)).isoformat(),
        "stage": "vegetative_growth",
    }).json()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    fake_resp = SimpleNamespace(text=json.dumps({"advice": [{
        "title": "Inspect tomato for pests", "what": "Walk the field and look at leaves.",
        "why": "Pest pressure can rise at this stage.", "how": "Take photos and share with KVK.",
        "when": "In two days", "avoid": "Do not spray any chemical.", "source_urls": [], "confidence": 0.8,
    }]}))
    fake_client = MagicMock()
    fake_client.aio.models.generate_content = AsyncMock(return_value=fake_resp)
    with patch("backend.farm.intelligence.get_weather_at", new=AsyncMock(return_value=_sample_weather("Task Field"))):
        with patch("google.genai.Client", return_value=fake_client):
            adv = client.get(f"/api/farm/cycles/{cycle['id']}/advice?farmer_id={farmer['id']}").json()

    assert adv["mode"] == "live_ai"
    assert len(adv["tasks_created"]) == 1
    notifs = client.get(f"/api/farm/notifications?farmer_id={farmer['id']}").json()["notifications"]
    assert any(n.get("category") == "advisory" for n in notifs)
