"""Unit and API tests for RaithaMithra backend."""

from __future__ import annotations

import asyncio
from fastapi.testclient import TestClient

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
    assert res_en["market"] == "Kolar"
    assert res_en["is_sample"] is True
    assert res_en["modal_price"] == 1780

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
