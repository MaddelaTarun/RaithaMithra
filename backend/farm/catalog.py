"""Crop growth-stage catalog loaded from curated ICAR/KVK guidance."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from backend.config import ROOT_DIR

CATALOG_PATH = ROOT_DIR / "backend" / "data" / "crop_catalog.json"
AREA_TO_ACRES = {"acres": 1.0, "acre": 1.0, "hectares": 2.47105, "hectare": 2.47105, "guntas": 0.025, "gunta": 0.025}


@lru_cache(maxsize=1)
def catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def find_crop(name: str) -> dict[str, Any] | None:
    query = (name or "").strip().lower()
    if not query:
        return None
    for crop in catalog()["crops"]:
        if query == crop["id"] or query == crop["name"].lower():
            return crop
        if any(query == alias.lower() for alias in crop.get("aliases", [])):
            return crop
    for crop in catalog()["crops"]:
        if query in crop["name"].lower() or any(query in alias.lower() for alias in crop.get("aliases", [])):
            return crop
    return None


def stages_for(crop_key: str | None) -> list[dict[str, Any]]:
    crop = find_crop(crop_key or "")
    return crop["stages"] if crop else catalog()["generic_stages"]


def stage_label(stage_key: str, crop_key: str | None = None) -> str:
    for stage in stages_for(crop_key):
        if stage["key"] == stage_key:
            return stage["label"]
    for stage in catalog()["generic_stages"]:
        if stage["key"] == stage_key:
            return stage["label"]
    return (stage_key or "unknown").replace("_", " ").title()


def stage_keys(crop_key: str | None = None) -> list[str]:
    return [s["key"] for s in stages_for(crop_key)]


def next_stage(stage_key: str, crop_key: str | None = None) -> str | None:
    keys = stage_keys(crop_key)
    try:
        idx = keys.index(stage_key)
    except ValueError:
        return None
    return keys[idx + 1] if idx + 1 < len(keys) else None


def expected_stage(days_after_sowing: int, crop_key: str | None = None) -> dict[str, Any] | None:
    """Suggest a stage window from elapsed days. Never used to change the saved stage."""
    for stage in stages_for(crop_key):
        if stage["start_day"] <= days_after_sowing <= stage["end_day"]:
            return dict(stage)
    return None


def harvest_window(sowing_date, crop_key: str | None) -> dict[str, str] | None:
    crop = find_crop(crop_key or "")
    if not crop or not sowing_date:
        return None
    from datetime import timedelta

    return {
        "start": (sowing_date + timedelta(days=crop["duration_min_days"])).isoformat(),
        "end": (sowing_date + timedelta(days=crop["duration_max_days"])).isoformat(),
        "basis": crop["source_title"],
        "source_url": crop["source_url"],
    }


def area_in_acres(area: float | None, unit: str | None) -> float | None:
    if area is None:
        return None
    return round(float(area) * AREA_TO_ACRES.get((unit or "acres").lower(), 1.0), 4)
