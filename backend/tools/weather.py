"""Live weather lookup and spraying advisory using Open-Meteo (no API key required)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
import httpx

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WMO_CONDITIONS = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Light rain",
    63: "Moderate rain",
    65: "Heavy rain",
    80: "Light showers",
    81: "Moderate showers",
    82: "Heavy showers",
    95: "Thunderstorm",
}


def _build_spray_advice(daily: list[dict[str, Any]]) -> dict[str, Any]:
    """Derive simple, safe spraying advice from a 3-day forecast."""
    rainy_days = [
        d["date"]
        for d in daily
        if (d.get("precipitation_mm") or 0) >= 2.0 or (d.get("precip_prob_pct") or 0) >= 50
    ]
    windy_days = [d["date"] for d in daily if (d.get("wind_max_kmh") or 0) >= 18.0]

    if rainy_days:
        dry_days = [d["date"] for d in daily if d["date"] not in rainy_days and d["date"] not in windy_days]
        next_window = dry_days[0] if dry_days else "after rain clears"
        return {
            "can_spray_today": daily[0]["date"] not in rainy_days and daily[0]["date"] not in windy_days,
            "recommendation": (
                f"Delay spraying on {', '.join(rainy_days)} due to likely rain. "
                f"Best calm, dry window: {next_window} early morning."
            ),
        }
    if windy_days and daily[0]["date"] in windy_days:
        return {
            "can_spray_today": False,
            "recommendation": "Avoid spraying today due to high winds (>=18 km/h). Spray early morning when winds are calm.",
        }
    return {
        "can_spray_today": True,
        "recommendation": "Conditions look dry and calm. Best spraying window is early morning (6 AM - 9 AM).",
    }


def _parse_forecast(data: dict[str, Any], display_name: str, days: int = 7) -> dict[str, Any]:
    cur = data.get("current") or {}
    d_raw = data.get("daily") or {}
    dates = (d_raw.get("time") or [])[: max(1, days)]
    daily = []
    for idx, date_str in enumerate(dates):
        w_code = (d_raw.get("weather_code") or [0])[idx] if idx < len(d_raw.get("weather_code") or []) else 0
        daily.append(
            {
                "date": date_str,
                "temp_max_c": (d_raw.get("temperature_2m_max") or [None])[idx],
                "temp_min_c": (d_raw.get("temperature_2m_min") or [None])[idx],
                "precipitation_mm": (d_raw.get("precipitation_sum") or [0])[idx],
                "precip_prob_pct": (d_raw.get("precipitation_probability_max") or [0])[idx],
                "wind_max_kmh": (d_raw.get("wind_speed_10m_max") or [0])[idx],
                "condition": WMO_CONDITIONS.get(w_code, "Variable"),
            }
        )

    spray = _build_spray_advice(daily) if daily else {
        "can_spray_today": False,
        "recommendation": "Forecast unavailable; check local weather before spraying.",
    }

    cur_code = cur.get("weather_code", 0)
    return {
        "location": display_name,
        "current": {
            "temperature_c": cur.get("temperature_2m"),
            "apparent_c": cur.get("apparent_temperature"),
            "humidity_pct": cur.get("relative_humidity_2m"),
            "wind_kmh": cur.get("wind_speed_10m"),
            "condition": WMO_CONDITIONS.get(cur_code, "Variable"),
        },
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "daily": daily,
        "spray_advice": spray,
        "source": {
            "initial": "O",
            "title": f"Open-Meteo — {display_name} forecast",
            "domain": "open-meteo.com",
            "url": "https://open-meteo.com/",
            "tagKey": "sourceWeather",
        },
    }


async def get_weather_at(latitude: float, longitude: float, label: str = "Farm", days: int = 7) -> dict[str, Any]:
    """Fetch a `days` day forecast for exact field coordinates. Never raises."""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                FORECAST_URL,
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,weather_code",
                    "forecast_days": max(1, days),
                    "timezone": "auto",
                },
            )
            resp.raise_for_status()
            return _parse_forecast(resp.json(), label, days)
    except Exception as exc:
        return {"error": f"Weather lookup failed: {exc}"}


async def search_locations(query: str, count: int = 5) -> list[dict[str, Any]]:
    """Search Open-Meteo geocoding API with smart fallback for 'City State' strings."""
    raw = (query or "").strip()
    if not raw:
        return []
    candidates = [raw]
    if "," in raw:
        candidates.append(raw.split(",", 1)[0].strip())
    parts = raw.split()
    if len(parts) > 1:
        candidates.append(parts[0].strip(","))
    seen: set[str] = set()
    async with httpx.AsyncClient(timeout=8.0) as client:
        for cand in candidates:
            key = cand.lower()
            if not cand or key in seen:
                continue
            seen.add(key)
            resp = await client.get(
                GEOCODE_URL,
                params={"name": cand, "count": count, "language": "en", "format": "json"},
            )
            resp.raise_for_status()
            results = resp.json().get("results") or []
            if results:
                in_results = [r for r in results if r.get("country_code") == "IN"]
                return in_results or results
    return []


async def reverse_geocode(latitude: float, longitude: float) -> dict[str, Any]:
    """Reverse geocode lat/lon to a readable town/district name using OpenStreetMap Nominatim."""
    url = "https://nominatim.openstreetmap.org/reverse"
    try:
        async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "RaithaMithra/1.0"}) as client:
            resp = await client.get(url, params={"lat": latitude, "lon": longitude, "format": "jsonv2", "accept-language": "en"})
            resp.raise_for_status()
            data = resp.json()
            addr = data.get("address") or {}
            place = addr.get("village") or addr.get("town") or addr.get("city") or addr.get("county") or addr.get("state_district")
            state = addr.get("state") or ""
            label = ", ".join(p for p in (place, state) if p) or data.get("display_name") or f"{latitude:.4f}, {longitude:.4f}"
            return {"label": label, "latitude": latitude, "longitude": longitude}
    except Exception as exc:
        return {"label": f"{latitude:.4f}, {longitude:.4f}", "latitude": latitude, "longitude": longitude, "error": str(exc)}


async def get_weather_forecast(location: str = "Kolar", days: int = 7) -> dict[str, Any]:
    """Fetch a `days` day weather forecast and spraying advisory for an Indian location.

    Never raises; returns {"error": ...} on failure.
    """
    loc_query = (location or "Kolar").strip()
    try:
        results = await search_locations(loc_query, count=5)
        if not results:
            return {"error": f"Could not find location '{loc_query}'."}

        # Prefer India match, and match state/admin1 if mentioned in the query.
        lower_q = loc_query.lower()
        chosen = next(
            (r for r in results if r.get("admin1") and r["admin1"].lower() in lower_q),
            next((r for r in results if r.get("country_code") == "IN"), results[0]),
        )
        display_name = chosen.get("name", loc_query)
        admin1 = chosen.get("admin1", "")
        full_location = f"{display_name}, {admin1}".strip(", ")

        async with httpx.AsyncClient(timeout=8.0) as client:
            fc_resp = await client.get(
                FORECAST_URL,
                params={
                    "latitude": chosen["latitude"],
                    "longitude": chosen["longitude"],
                    "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,weather_code",
                    "forecast_days": max(1, days),
                    "timezone": "auto",
                },
            )
            fc_resp.raise_for_status()
            result = _parse_forecast(fc_resp.json(), display_name)
            result["location"] = full_location
            return result
    except Exception as exc:
        return {"error": f"Weather lookup failed: {exc}"}
