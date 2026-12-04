"""Live mandi price lookup via data.gov.in Agmarknet, live web search/fetch, and offline fallback."""

from __future__ import annotations

import asyncio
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
    "pyaaz": "Onion",
    "प्याज": "Onion",
    "ಈರುಳ್ಳಿ": "Onion",
    "வெங்காயம்": "Onion",
    "potato": "Potato",
    "aloo": "Potato",
    "batata": "Potato",
    "आलू": "Potato",
    "ಆಲೂಗಡ್ಡೆ": "Potato",
    "உருளைக்கிழங்கு": "Potato",
    "maize": "Maize",
    "corn": "Maize",
    "makka": "Maize",
    "ಮಕ್ಕೆಜೋಳ": "Maize",
    "ಮೆಕ್ಕೆಜೋಳ": "Maize",
    "मक्का": "Maize",
    "groundnut": "Groundnut",
    "peanut": "Groundnut",
    "ಶೇಂಗಾ": "Groundnut",
    "ಕಡಲೆಕಾಯಿ": "Groundnut",
    "मूंगफली": "Groundnut",
    "நிலக்கடலை": "Groundnut",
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
    "பீன்ஸ்": "Beans",
    "chilli": "Green Chilli",
    "green chilli": "Green Chilli",
    "mirchi": "Green Chilli",
    "मिर्च": "Green Chilli",
    "ಹಸಿರು ಮೆಣಸಿನಕಾಯಿ": "Green Chilli",
    "ಮೆಣಸಿನಕಾಯಿ": "Green Chilli",
    "மிளகாய்": "Green Chilli",
    "paddy": "Paddy",
    "rice": "Paddy",
    "धान": "Paddy",
    "ಭತ್ತ": "Paddy",
    "நெல்": "Paddy",
    "sugarcane": "Sugarcane",
    "sugar cane": "Sugarcane",
    "ganna": "Sugarcane",
    "गन्ना": "Sugarcane",
    "ಕಬ್ಬು": "Sugarcane",
    "கரும்பு": "Sugarcane",
}

MARKET_ALIASES = {
    "ಕೋಲಾರ": "Kolar",
    "कोलार": "Kolar",
    "கோலார்": "Kolar",
    "ಬೆಂಗಳೂರು": "Bengaluru",
    "बेंगलुरु": "Bengaluru",
    "பெங்களூரு": "Bengaluru",
    "bangalore": "Bengaluru",
    "ಮೈಸೂರು": "Mysuru",
    "मैसूर": "Mysuru",
    "mysore": "Mysuru",
    "ಮಂಡ್ಯ": "Mandya",
    "ಹುಬ್ಬಳ್ಳಿ": "Hubballi",
    "hubli": "Hubballi",
    "ಚಿತ್ರದುರ್ಗ": "Chitradurga",
    "नासिक": "Nashik",
    "ನಾಸಿಕ್": "Nashik",
}

MARKET_STATES = {
    "kolar": "karnataka",
    "bengaluru": "karnataka",
    "mysuru": "karnataka",
    "mandya": "karnataka",
    "hubballi": "karnataka",
    "chitradurga": "karnataka",
    "nashik": "maharashtra",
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


def _normalize_market(name: str) -> str:
    cleaned = (name or "").strip().lower()
    if cleaned in MARKET_ALIASES:
        return MARKET_ALIASES[cleaned]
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

        def _row_from_record(rec: dict[str, Any]) -> dict[str, Any]:
            return {
                "commodity": rec.get("commodity", commodity),
                "market": rec.get("market", market),
                "state": rec.get("state", ""),
                "min_price": int(float(rec.get("min_price", 0))),
                "modal_price": int(float(rec.get("modal_price", 0))),
                "max_price": int(float(rec.get("max_price", 0))),
                "unit": "INR/quintal",
                "date": rec.get("arrival_date", ""),
            }

        formatted = [_row_from_record(rec) for rec in records]
        primary = formatted[0]
        label = primary["market"] if market else "India mandis"
        return {
            **primary,
            "markets": formatted,
            "is_sample": False,
            "source": {
                "initial": "A",
                "title": f"Agmarknet — {label} live prices",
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
        state_slug = MARKET_STATES.get(mkt_slug)
        if state_slug:
            candidate_urls.append(f"{COMMODITY_ONLINE_BASE}/{comm_slug}/{state_slug}/{mkt_slug}")
    candidate_urls.append(f"{COMMODITY_ONLINE_BASE}/{comm_slug}")

    timeout = httpx.Timeout(3.5, connect=1.5)
    async with httpx.AsyncClient(headers=BROWSER_HEADERS, follow_redirects=True, timeout=timeout) as client:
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
                    if "(" in row_market and ")" not in row_market:
                        row_market = row_market.split("(", 1)[0].strip()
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
                        return {**matched[0], "markets": matched[:3]}
                    # Specific market was requested; never return a different market row as a substitute.
                    continue

                # No market specified: return up to 5 distinct available markets.
                seen_markets: set[str] = set()
                distinct: list[dict[str, Any]] = []
                for row in parsed_rows:
                    mk = row["market"].lower()
                    if mk not in seen_markets:
                        seen_markets.add(mk)
                        distinct.append(row)
                    if len(distinct) >= 5:
                        break
                first = distinct[0]
                return {
                    **first,
                    "markets": [
                        {k: r[k] for k in ("commodity", "market", "variety", "min_price", "modal_price", "max_price", "unit", "date")}
                        for r in distinct
                    ],
                    "source": {
                        "initial": "C",
                        "title": f"CommodityOnline — {commodity.title()} prices",
                        "domain": "commodityonline.com",
                        "url": str(resp.url),
                        "tagKey": "sourceOfficial",
                    },
                }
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


def list_sample_mandi(market: str = "", limit: int = 3) -> list[dict[str, Any]]:
    """Return sample mandi rows for UI context rail."""
    settings = get_settings()
    rows = _load_sample_data(settings.data_dir)
    if market:
        matched = [r for r in rows if market.lower() in r["market"].lower()]
        return matched[:limit]
    return rows[:limit]


def _lookup_sample_mandi(norm_commodity: str, clean_market: str, data_dir: Path) -> dict[str, Any] | None:
    """Lookup commodity/market in curated sample mandi JSON as offline/rate-limit fallback.

    When clean_market is specified, strictly respects that market (never substitutes a different market).
    When clean_market is empty, returns prices across all available markets for that commodity.
    """
    rows = _load_sample_data(data_dir)
    comm_lower = norm_commodity.lower()
    mkt_lower = clean_market.lower()

    matches = [
        r
        for r in rows
        if comm_lower == r["commodity"].lower()
        and (not mkt_lower or mkt_lower in r["market"].lower())
    ]
    if not matches:
        matches = [
            r
            for r in rows
            if comm_lower in r["commodity"].lower()
            and (not mkt_lower or mkt_lower in r["market"].lower())
        ]
    if not matches:
        return None

    row = matches[0]
    title_market = row["market"] if clean_market else f"{norm_commodity} across markets"
    return {
        **row,
        "markets": matches,
        "is_sample": True,
        "note": "Sample reference data (live mandi feed unavailable).",
        "source": {
            "initial": "A",
            "title": f"Agmarknet — {title_market} APMC prices (sample)",
            "domain": "agmarknet.gov.in",
            "url": "https://agmarknet.gov.in/",
            "tagKey": "sourceSample",
        },
    }


async def get_mandi_price(
    commodity: str = "Tomato",
    market: str = "",
    allow_sample_fallback: bool = True,
) -> dict[str, Any]:
    """Fetch live mandi prices first (Agmarknet API -> live web fetch -> Gemini web search),
    falling back to curated sample JSON when live feeds are unavailable.

    Never raises; returns {"error": ...} if the commodity is unknown or unavailable.
    """
    settings = get_settings()
    norm_commodity = _normalize_commodity(commodity)
    clean_market = _normalize_market(market)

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

        web_live = None
        try:
            web_live = await asyncio.wait_for(
                _fetch_web_mandi(norm_commodity, clean_market), timeout=3.0
            )
        except Exception:
            web_live = None
        if web_live:
            return web_live

        search_live = await _fetch_gemini_web_search(
            norm_commodity, clean_market, settings.gemini_api_key, settings.gemini_model
        )
        if search_live:
            return search_live

        if allow_sample_fallback:
            sample = _lookup_sample_mandi(norm_commodity, clean_market, settings.data_dir)
            if sample:
                return sample

        return {
            "error": f"Could not fetch mandi price for '{commodity}' in '{market or 'India'}'."
        }
    except Exception as exc:
        return {"error": f"Live mandi lookup failed: {exc}"}
