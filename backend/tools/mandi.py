"""Live mandi price lookup via data.gov.in Agmarknet, live web search/fetch, and offline fallback."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

import httpx
from google import genai
from google.genai import types

from backend.config import get_settings

AGMARKNET_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
COMMODITY_ONLINE_BASE = "https://www.commodityonline.com/mandiprices"
BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
}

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
    "carrot": "Carrot",
    "gajar": "Carrot",
    "गाजर": "Carrot",
    "ಕ್ಯಾರೆಟ್": "Carrot",
    "கேரட்": "Carrot",
    "cabbage": "Cabbage",
    "पत्ता गोभी": "Cabbage",
    "ಎಲೆಕೋಸು": "Cabbage",
    "முட்டைக்கோஸ்": "Cabbage",
    "beans": "Beans",
    "ಬೀನ್ಸ್": "Beans",
    "chilli": "Green Chilli",
    "green chilli": "Green Chilli",
    "mirchi": "Green Chilli",
    "मिर्च": "Green Chilli",
    "ಮೆಣಸಿನಕಾಯಿ": "Green Chilli",
    "மிளகாய்": "Green Chilli",
    "paddy": "Paddy",
    "rice": "Paddy",
    "धान": "Paddy",
    "ಭತ್ತ": "Paddy",
    "நெல்": "Paddy",
}

PRICE_ROW_RE = re.compile(
    r"^(?P<market>.+?)\s+(?P<variety>.+?)\s+₹\s*(?P<modal>\d+(?:\.\d+)?)/Kg\s*\(₹\s*(?P<min>\d+(?:\.\d+)?)\s*-\s*₹\s*(?P<max>\d+(?:\.\d+)?)\)\s+(?P<date>\d{1,2}\s+[A-Za-z]{3}\s+\d{4})",
    re.IGNORECASE,
)


def _load_sample_data(data_dir: Path) -> list[dict[str, Any]]:
    path = data_dir / "mandi_sample.json"
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _normalize_commodity(name: str) -> str:
    cleaned = (name or "").strip().lower()
    if cleaned in COMMODITY_ALIASES:
        return COMMODITY_ALIASES[cleaned]
    return (name or "").strip()


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (value or "").strip().lower()).strip("-")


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


async def _fetch_web_mandi(commodity: str, market: str) -> dict[str, Any] | None:
    """Fetch live wholesale mandi price from public CommodityOnline pages."""
    comm_slug = _slugify(commodity)
    mkt_slug = _slugify(market)
    if not comm_slug:
        return None

    candidate_urls: list[str] = []
    if mkt_slug:
        candidate_urls.append(f"{COMMODITY_ONLINE_BASE}/{comm_slug}/karnataka/{mkt_slug}")
    candidate_urls.append(f"{COMMODITY_ONLINE_BASE}/{comm_slug}")

    async with httpx.AsyncClient(headers=BROWSER_HEADERS, follow_redirects=True, timeout=6.0) as client:
        for url in candidate_urls:
            try:
                resp = await client.get(url)
                if resp.status_code != 200:
                    continue
                rows_raw = re.findall(r"<tr[^>]*>(.*?)</tr>", resp.text, re.S)
                parsed_rows: list[dict[str, Any]] = []
                for row_html in rows_raw:
                    cell_text = html.unescape(re.sub(r"<[^>]+>", " ", row_html))
                    cell_text = re.sub(r"\s+", " ", cell_text).strip()
                    # Cut off trailing SEO summary after '-->' if present
                    cell_text = cell_text.split("-->")[0].strip()
                    m = PRICE_ROW_RE.match(cell_text)
                    if not m:
                        continue
                    row_market = m.group("market").strip()
                    parsed_rows.append(
                        {
                            "commodity": commodity.title(),
                            "market": row_market,
                            "variety": m.group("variety").strip(),
                            "min_price": int(round(float(m.group("min")) * 100)),
                            "modal_price": int(round(float(m.group("modal")) * 100)),
                            "max_price": int(round(float(m.group("max")) * 100)),
                            "unit": "INR/quintal",
                            "date": m.group("date").strip(),
                            "is_sample": False,
                            "source": {
                                "initial": "C",
                                "title": f"CommodityOnline — {row_market} {commodity.title()} prices",
                                "domain": "commodityonline.com",
                                "url": str(resp.url),
                                "tagKey": "sourceOfficial",
                            },
                        }
                    )

                if not parsed_rows:
                    continue

                if market:
                    mkt_lower = market.lower()
                    matched = [r for r in parsed_rows if mkt_lower in r["market"].lower()]
                    if matched:
                        return matched[0]
                return parsed_rows[0]
            except Exception:
                continue
    return None


async def _fetch_gemini_web_search(commodity: str, market: str, api_key: str, model: str) -> dict[str, Any] | None:
    """Fallback live web search using Gemini Google Search grounding."""
    if not api_key:
        return None
    try:
        client = genai.Client(api_key=api_key)
        place = f"in {market} mandi" if market else "in Karnataka/India mandis"
        prompt = (
            f"Search the internet for today's or the latest wholesale APMC mandi price of {commodity} {place} "
            "in INR per quintal (minimum, modal/average, maximum price, market name, and date). "
            "Be concise and state only prices found in search results."
        )
        resp = await client.aio.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
                temperature=0.1,
            ),
        )
        summary = (resp.text or "").strip()
        if not summary:
            return None

        source_url = "https://agmarknet.gov.in/"
        source_title = f"Web search — {commodity.title()} mandi price"
        gm = resp.candidates[0].grounding_metadata if resp.candidates else None
        if gm and gm.grounding_chunks:
            web = getattr(gm.grounding_chunks[0], "web", None)
            if web and getattr(web, "uri", None):
                source_url = web.uri
                source_title = getattr(web, "title", None) or source_title

        return {
            "commodity": commodity.title(),
            "market": market or "India",
            "live_summary": summary,
            "is_sample": False,
            "source": {
                "initial": "G",
                "title": source_title,
                "domain": "google.com",
                "url": source_url,
                "tagKey": "sourceOfficial",
            },
        }
    except Exception:
        return None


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
    """Fetch live mandi prices strictly from the internet (Agmarknet API -> live web fetch -> Gemini web search).

    Never uses hardcoded price data and never raises; returns {"error": ...} if unavailable.
    """
    settings = get_settings()
    norm_commodity = _normalize_commodity(commodity)
    clean_market = (market or "").strip()

    if not norm_commodity:
        return {"error": "Please specify a crop or commodity name."}

    try:
        if settings.data_gov_api_key:
            try:
                live = await _fetch_live_agmarknet(norm_commodity, clean_market, settings.data_gov_api_key)
                if live:
                    return live
            except Exception:
                pass

        web_live = await _fetch_web_mandi(norm_commodity, clean_market)
        if web_live:
            return web_live

        search_live = await _fetch_gemini_web_search(
            norm_commodity, clean_market, settings.gemini_api_key, settings.gemini_model
        )
        if search_live:
            return search_live

        return {
            "error": f"Could not fetch live online mandi price for '{commodity}' in '{market or 'India'}'."
        }
    except Exception as exc:
        return {"error": f"Live mandi lookup failed: {exc}"}
