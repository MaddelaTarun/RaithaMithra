"""Build small, weather-aware tasks from a crop plan."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from backend.farm.crops import crop_by_key
from backend.farm.parser import parse_date

MONTH_NAMES = {
    "en": ("January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"),
    "hi": ("जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई",
           "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"),
    "kn": ("ಜನವರಿ", "ಫೆಬ್ರವರಿ", "ಮಾರ್ಚ್", "ಏಪ್ರಿಲ್", "ಮೇ", "ಜೂನ್", "ಜುಲೈ",
           "ಆಗಸ್ಟ್", "ಸೆಪ್ಟೆಂಬರ್", "ಅಕ್ಟೋಬರ್", "ನವೆಂಬರ್", "ಡಿಸೆಂಬರ್"),
    "ta": ("ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்", "ஜூலை",
           "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்"),
}


def month_range(months: tuple[int, ...], lang: str = "en") -> str:
    names = MONTH_NAMES.get(lang, MONTH_NAMES["en"])
    ordered = sorted({m for m in months if 1 <= m <= 12})
    return ", ".join(names[m - 1] for m in ordered)


def build_tasks(plot: dict[str, Any], today: date | None = None) -> list[dict[str, str]]:
    today = today or date.today()
    crop = crop_by_key(plot.get("crop_key", ""))
    sowing = parse_date(plot.get("sowing_date")) or today
    stage = plot.get("stage", "planning")
    tasks: list[dict[str, str]] = []

    def add(kind: str, due: date, detail: str = "") -> None:
        tasks.append({"kind": kind, "due_date": due.isoformat(), "detail": detail})

    if stage == "planning":
        sow_day = max(sowing, today)
        prep = sow_day - timedelta(days=3)
        if prep >= today:
            add("prepare", prep, "Clear the field and mix compost before sowing.")
        add("sowing", sow_day, "Sow in the morning. Keep 30 cm between rows.")

    water_interval = crop.water_interval_days if crop else 7
    water_start = max(sowing, today)
    for index in range(1, 4):
        add(
            "watering",
            water_start + timedelta(days=water_interval * index),
            "Water early morning or evening. Do not flood the roots.",
        )

    spray_start = crop.spray_start_day if crop else 25
    spray_every = crop.spray_interval_days if crop else 14
    spray_base = sowing + timedelta(days=spray_start)
    if spray_base < today:
        spray_base = today + timedelta(days=1)
    for index in range(2):
        add(
            "spraying",
            spray_base + timedelta(days=spray_every * index),
            "Spray only in the early morning (6-9 AM) when it is dry and calm.",
        )

    if crop:
        weed_day = max(sowing + timedelta(days=20), today + timedelta(days=2))
        add("weeding", weed_day, "Remove weeds by hand around the plants.")

    tasks.sort(key=lambda item: item["due_date"])
    return tasks


def _rainy_dates(weather: dict[str, Any]) -> set[str]:
    rainy: set[str] = set()
    for day in weather.get("daily") or []:
        precipitation = day.get("precipitation_mm") or 0
        probability = day.get("precip_prob_pct") or 0
        if precipitation >= 2.0 or probability >= 50:
            if day.get("date"):
                rainy.add(str(day["date"]))
    return rainy


def _windy_dates(weather: dict[str, Any]) -> set[str]:
    return {
        str(day["date"])
        for day in (weather.get("daily") or [])
        if (day.get("wind_max_kmh") or 0) >= 18.0 and day.get("date")
    }


def weather_adjusted_tasks(
    tasks: list[dict[str, Any]],
    weather: dict[str, Any] | None,
    today: date | None = None,
) -> list[dict[str, Any]]:
    """Move watering/spraying tasks out of rain or wind windows."""
    today = today or date.today()
    if not weather or weather.get("error"):
        return tasks
    rainy = _rainy_dates(weather)
    windy = _windy_dates(weather)
    if not rainy and not windy:
        return tasks

    for task in tasks:
        if task.get("status") not in (None, "pending"):
            continue
        kind = task.get("kind")
        if kind not in {"watering", "spraying"}:
            continue
        due = parse_date(str(task.get("due_date") or ""))
        if due is None or due > today + timedelta(days=4):
            continue

        blocking = rainy if kind == "watering" else (rainy | windy)
        if not any((due + timedelta(days=offset)).isoformat() in blocking for offset in (0, 1)):
            continue

        for offset in range(2, 6):
            candidate = due + timedelta(days=offset)
            if candidate.isoformat() not in blocking:
                rain_day = min(
                    (d for d in rainy if d >= due.isoformat()),
                    default=None,
                )
                if kind == "watering":
                    reason = f"Rain is expected on {rain_day}, so watering moved." if rain_day else "Rain is expected, so watering moved."
                else:
                    reason = "Rain or strong wind is expected, so spraying moved."
                task["due_date"] = candidate.isoformat()
                task["detail"] = reason
                break
    return tasks
