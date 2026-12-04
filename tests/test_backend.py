"""Unit and API tests for RaithaMithra backend."""

from __future__ import annotations

import asyncio
from fastapi.testclient import TestClient

from backend.config import get_settings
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
