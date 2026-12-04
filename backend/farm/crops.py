"""Crop calendar and multilingual crop-name matching.

Kept deliberately small and deterministic so voice parsing still works when
the LLM is unavailable (rate limit, no key, network failure).
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class CropInfo:
    key: str
    names: tuple[str, ...]
    sowing_months: tuple[int, ...]
    water_interval_days: int
    spray_start_day: int
    spray_interval_days: int
    season: str = ""


CROPS: dict[str, CropInfo] = {
    "potato": CropInfo(
        "potato",
        ("potato", "aloo", "आलू", "आलु", "ಆಲೂಗಡ್ಡೆ", "ಆಲೂ", "உருளைக்கிழங்கு"),
        (10, 11, 12, 1),
        water_interval_days=7,
        spray_start_day=25,
        spray_interval_days=14,
        season="Rabi",
    ),
    "tomato": CropInfo(
        "tomato",
        ("tomato", "टमाटर", "ಟೊಮೆಟೊ", "தக்காளி"),
        (6, 7, 8, 11, 12, 1),
        water_interval_days=5,
        spray_start_day=20,
        spray_interval_days=10,
        season="Kharif / Rabi",
    ),
    "onion": CropInfo(
        "onion",
        ("onion", "pyaz", "प्याज", "ईरुळ्ळी", "ಈರುಳ್ಳಿ", "வெங்காயம்"),
        (10, 11, 12, 1),
        water_interval_days=8,
        spray_start_day=30,
        spray_interval_days=15,
        season="Rabi",
    ),
    "chilli": CropInfo(
        "chilli",
        ("chilli", "chili", "mirchi", "मिर्च", "ಮೆಣಸಿನಕಾಯಿ", "மிளகாய்"),
        (6, 7, 8, 9),
        water_interval_days=6,
        spray_start_day=25,
        spray_interval_days=12,
        season="Kharif",
    ),
    "brinjal": CropInfo(
        "brinjal",
        ("brinjal", "eggplant", "बैंगन", "ಬದನೆಕಾಯಿ", "கத்தரிக்காய்"),
        (6, 7, 8, 12, 1),
        water_interval_days=6,
        spray_start_day=25,
        spray_interval_days=12,
    ),
    "maize": CropInfo(
        "maize",
        ("maize", "corn", "मक्का", "ಮೆಕ್ಕೆಜೋಳ", "மக்காச்சோளம்"),
        (6, 7, 8, 9, 10),
        water_interval_days=8,
        spray_start_day=30,
        spray_interval_days=15,
        season="Kharif",
    ),
    "ragi": CropInfo(
        "ragi",
        ("ragi", "finger millet", "रागी", "ರಾಗಿ", "கேழ்வரகு"),
        (6, 7, 8),
        water_interval_days=10,
        spray_start_day=30,
        spray_interval_days=20,
        season="Kharif",
    ),
    "paddy": CropInfo(
        "paddy",
        ("paddy", "rice", "धान", "चावल", "ಭತ್ತ", "ಅಕ್ಕಿ", "நெல்", "அரிசி"),
        (6, 7, 8),
        water_interval_days=4,
        spray_start_day=30,
        spray_interval_days=15,
        season="Kharif",
    ),
    "wheat": CropInfo(
        "wheat",
        ("wheat", "गेहूं", "गेहूँ", "ಗೋಧಿ", "கோதுமை"),
        (10, 11, 12),
        water_interval_days=10,
        spray_start_day=35,
        spray_interval_days=20,
        season="Rabi",
    ),
    "groundnut": CropInfo(
        "groundnut",
        ("groundnut", "peanut", "मूंगफली", "ಶೇಂಗಾ", "ನೆಲಗಡಲೆ", "வேர்க்கடலை"),
        (6, 7, 8, 12, 1),
        water_interval_days=8,
        spray_start_day=30,
        spray_interval_days=15,
    ),
    "sugarcane": CropInfo(
        "sugarcane",
        ("sugarcane", "गन्ना", "ಕಬ್ಬು", "கரும்பு"),
        (10, 11, 12, 1, 2),
        water_interval_days=10,
        spray_start_day=45,
        spray_interval_days=30,
    ),
    "banana": CropInfo(
        "banana",
        ("banana", "केला", "ಬಾಳೆ", "வாழை"),
        (6, 7, 8, 9, 2, 3),
        water_interval_days=5,
        spray_start_day=30,
        spray_interval_days=20,
    ),
    "coconut": CropInfo(
        "coconut",
        ("coconut", "नारियल", "ತೆಂಗು", "தென்னை"),
        (6, 7, 8),
        water_interval_days=7,
        spray_start_day=45,
        spray_interval_days=30,
    ),
    "mango": CropInfo(
        "mango",
        ("mango", "आम", "ಮಾವು", "மாம்பழம்"),
        (6, 7, 8),
        water_interval_days=10,
        spray_start_day=30,
        spray_interval_days=20,
    ),
    "coffee": CropInfo(
        "coffee",
        ("coffee", "कॉफी", "ಕಾಫಿ", "காபி"),
        (6, 7, 8),
        water_interval_days=8,
        spray_start_day=40,
        spray_interval_days=25,
    ),
    "arecanut": CropInfo(
        "arecanut",
        ("arecanut", "areca nut", "betel nut", "सुपारी", "ಅಡಿಕೆ", "பாக்கு"),
        (6, 7),
        water_interval_days=7,
        spray_start_day=40,
        spray_interval_days=25,
    ),
    "cotton": CropInfo(
        "cotton",
        ("cotton", "कपास", "ಹತ್ತಿ", "பருத்தி"),
        (6, 7, 8),
        water_interval_days=10,
        spray_start_day=30,
        spray_interval_days=15,
    ),
    "cabbage": CropInfo(
        "cabbage",
        ("cabbage", "पत्तागोभी", "ಎಲೆಕೋಸು", "முட்டைக்கோஸ்"),
        (8, 9, 10, 11),
        water_interval_days=6,
        spray_start_day=25,
        spray_interval_days=12,
    ),
    "carrot": CropInfo(
        "carrot",
        ("carrot", "गाजर", "ಕ್ಯಾರೆಟ್", "கேரட்"),
        (8, 9, 10, 11),
        water_interval_days=6,
        spray_start_day=30,
        spray_interval_days=15,
    ),
    "beans": CropInfo(
        "beans",
        ("beans", "bean", "सेम", "ಬೀನ್ಸ್", "ಅವರೆ", "அவரை"),
        (6, 7, 8, 9),
        water_interval_days=5,
        spray_start_day=25,
        spray_interval_days=12,
    ),
}

_ALIAS_INDEX: dict[str, str] = {}
for _key, _info in CROPS.items():
    _ALIAS_INDEX[_key] = _key
    for _name in _info.names:
        _ALIAS_INDEX[_name.lower()] = _key


def match_crop(text: str) -> CropInfo | None:
    """Find the first crop mentioned in any supported language."""
    lowered = (text or "").lower()
    if not lowered:
        return None
    # Longer aliases first so "finger millet" wins over shorter aliases.
    for alias in sorted(_ALIAS_INDEX, key=len, reverse=True):
        if not alias:
            continue
        if re.fullmatch(r"[a-z ]+", alias):
            if re.search(r"\b" + re.escape(alias) + r"\b", lowered):
                return CROPS[_ALIAS_INDEX[alias]]
        elif alias in lowered:
            return CROPS[_ALIAS_INDEX[alias]]
    return None


def crop_by_key(key: str) -> CropInfo | None:
    return CROPS.get((key or "").strip().lower())


LOCAL_CROP_NAMES = {
    "potato": {"hi": "आलू", "kn": "ಆಲೂಗಡ್ಡೆ", "ta": "உருளைக்கிழங்கு"},
    "tomato": {"hi": "टमाटर", "kn": "ಟೊಮೆಟೊ", "ta": "தக்காளி"},
    "onion": {"hi": "प्याज", "kn": "ಈರುಳ್ಳಿ", "ta": "வெங்காயம்"},
    "chilli": {"hi": "मिर्च", "kn": "ಮೆಣಸಿನಕಾಯಿ", "ta": "மிளகாய்"},
    "brinjal": {"hi": "बैंगन", "kn": "ಬದನೆಕಾಯಿ", "ta": "கத்தரிக்காய்"},
    "maize": {"hi": "मक्का", "kn": "ಮೆಕ್ಕೆಜೋಳ", "ta": "மக்காச்சோளம்"},
    "ragi": {"hi": "रागी", "kn": "ರಾಗಿ", "ta": "கேழ்வரகு"},
    "paddy": {"hi": "धान", "kn": "ಭತ್ತ", "ta": "நெல்"},
    "wheat": {"hi": "गेहूं", "kn": "ಗೋಧಿ", "ta": "கோதுமை"},
    "groundnut": {"hi": "मूंगफली", "kn": "ಶೇಂಗಾ", "ta": "வேர்க்கடலை"},
    "sugarcane": {"hi": "गन्ना", "kn": "ಕಬ್ಬು", "ta": "கரும்பு"},
    "banana": {"hi": "केला", "kn": "ಬಾಳೆ", "ta": "வாழை"},
    "coconut": {"hi": "नारियल", "kn": "ತೆಂಗು", "ta": "தென்னை"},
    "mango": {"hi": "आम", "kn": "ಮಾವು", "ta": "மாம்பழம்"},
    "coffee": {"hi": "कॉफी", "kn": "ಕಾಫಿ", "ta": "காபி"},
    "arecanut": {"hi": "सुपारी", "kn": "ಅಡಿಕೆ", "ta": "பாக்கு"},
    "cotton": {"hi": "कपास", "kn": "ಹತ್ತಿ", "ta": "பருத்தி"},
    "cabbage": {"hi": "पत्तागोभी", "kn": "ಎಲೆಕೋಸು", "ta": "முட்டைக்கோஸ்"},
    "carrot": {"hi": "गाजर", "kn": "ಕ್ಯಾರೆಟ್", "ta": "கேரட்"},
    "beans": {"hi": "सेम", "kn": "ಬೀನ್ಸ್", "ta": "அவரை"},
}


def crop_display_name(key: str, lang: str = "en") -> str:
    if lang != "en":
        local = LOCAL_CROP_NAMES.get(key or "", {}).get(lang)
        if local:
            return local
    return (key or "crop").replace("_", " ").title()

