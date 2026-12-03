"""Mandi price lookup with optional live data.gov.in Agmarknet and reliable sample JSON fallback."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import httpx

from backend.config import get_settings

AGMARKNET_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"

COMMODITY_ALIASES = {
    "tomato": "Tomato",
    "tamatar": "Tomato",
    "टमाटर": "Tomato",
    "ಟೊಮೆಟೊ": "Tomato",
    "தக்காளி": "Tomato",
    "ragi": "Ragi",
    "finger millet": "Ragi",
    "रागी": "Ragi",
    "ರಾಗಿ": "Ragi",
    "கேழ்வரகு": "Ragi",
    "onion": "Onion",
    "pyaj": "Onion",
    "प्याज": "Onion",
    "ಈರುಳ್ಳಿ": "Onion",
    "வெங்காயம்": "Onion",
    "potato": "Potato",
    "aloo": "Potato",
    "आलू": "Potato",
    "ಆಲೂಗಡ್ಡೆ": "Potato",
    "உருளைக்கிழங்கு": "Potato",
    "maize": "Maize",
    "corn": "Maize",
    "ಮಕ್ಕೆಜೋಳ": "Maize",
    "मक्का": "Maize",
    "groundnut": "Groundnut",
    "peanut": "Groundnut",
    "ಶೇಂಗಾ": "Groundnut",
    "मूंगफली": "Groundnut",
}


def _load_sample_data(data_dir: Path) -> list[dict[str, Any]]:
    path = data_dir / "mandi_sample.json"
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _normalize_commodity(name: str) -> str:
    cleaned = (name or "").strip().lower()
    if cleaned in COMMODITY_ALIASES:
        return COMMODITY_ALIASES[cleaned]
    return (name or "").strip()


async def _fetch_live_agmarknet(commodity: str, market: str, api_key: str) -> dict[str, Any] | None:
    params: dict[str, Any] = {
        "api-key": api_key,
        "format": "json",
        "limit": 5,
    }
    if commodity:
        params["filters[commodity]"] = commodity
    if market:
        params["filters[market]"] = market

    async with httpx.AsyncClient(timeout=6.0) as client:
        resp = await client.get(AGMARKNET_URL, params=params)
        resp.raise_for_status()
        records = resp.json().get("records") or []
        if not records:
            return None
        r = records[0]
        return {
            "commodity": r.get("commodity", commodity),
            "market": r.get("market", market),
            "state": r.get("state", ""),
            "min_price": int(float(r.get("min_price", 0))),
            "modal_price": int(float(r.get("modal_price", 0))),
            "max_price": int(float(r.get("max_price", 0))),
            "unit": "INR/quintal",
            "date": r.get("arrival_date", ""),
            "is_sample": False,
            "source": {
                "initial": "A",
                "title": f"Agmarknet — {r.get('market', market)} live prices",
                "domain": "agmarknet.gov.in",
                "url": "https://agmarknet.gov.in/",
                "tagKey": "sourceOfficial",
            },
        }


def list_sample_mandi(market: str = "Kolar", limit: int = 3) -> list[dict[str, Any]]:
    """Return sample mandi rows for UI context rail."""
    settings = get_settings()
    rows = _load_sample_data(settings.data_dir)
    if market:
        matched = [r for r in rows if market.lower() in r["market"].lower()]
        if matched:
            return matched[:limit]
    return rows[:limit]


async def get_mandi_price(commodity: str = "Tomato", market: str = "Kolar") -> dict[str, Any]:
    """Fetch mandi prices (live Agmarknet if key configured, otherwise curated sample JSON).

    Never raises; returns {"error": ...} if no matching commodity is found.
    """
    settings = get_settings()
    norm_commodity = _normalize_commodity(commodity)
    clean_market = (market or "").strip()

    try:
        if settings.data_gov_api_key and norm_commodity:
            try:
                live = await _fetch_live_agmarknet(norm_commodity, clean_market, settings.data_gov_api_key)
                if live:
                    return live
            except Exception:
                # Fall back silently to sample data so demo never breaks
                pass

        rows = _load_sample_data(settings.data_dir)
        comm_lower = norm_commodity.lower()
        mkt_lower = clean_market.lower()

        exact = [
            r
            for r in rows
            if (not comm_lower or comm_lower in r["commodity"].lower())
            and (not mkt_lower or mkt_lower in r["market"].lower())
        ]
        if not exact and comm_lower:
            exact = [r for r in rows if comm_lower in r["commodity"].lower()]

        if not exact:
            return {
                "error": f"No mandi price data found for '{commodity}' in '{market or 'available markets'}'."
            }

        row = exact[0]
        return {
            **row,
            "is_sample": True,
            "note": "Sample demo data (not a live mandi feed).",
            "source": {
                "initial": "A",
                "title": f"Agmarknet — {row['market']} APMC prices",
                "domain": "agmarknet.gov.in",
                "url": "https://agmarknet.gov.in/",
                "tagKey": "sourceSample",
            },
        }
    except Exception as exc:
        return {"error": f"Mandi lookup failed: {exc}"}
