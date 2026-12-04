"""Turn a farmer's voice message into a structured crop plan.

The deterministic parser runs first (works offline and does not spend Gemini
quota). If important fields are missing we ask Gemini to fill the gaps, and
silently fall back to the rules if the API is unavailable or rate-limited.
"""

from __future__ import annotations

import asyncio
import json
import re
from datetime import date, datetime, timedelta
from typing import Any

from backend.config import get_settings
from backend.farm.crops import CropInfo, crop_by_key, match_crop

KNOWN_LOCATIONS = (
    "chikkaballapur", "chikkamagaluru", "chamarajanagar", "dakshina kannada",
    "uttara kannada", "bengaluru rural", "bengaluru", "bangalore", "mysuru",
    "mysore", "tumakuru", "tumkur", "davanagere", "shivamogga", "shimoga",
    "kalaburagi", "gulbarga", "vijayapura", "bijapur", "belagavi", "belgaum",
    "raichur", "ballari", "bellary", "chitradurga", "hassan", "mandya",
    "kolar", "kodagu", "coorg", "udupi", "yadgir", "bidar", "koppal",
    "gadag", "haveri", "bagalkot", "ramanagara", "kanakapura", "doddaballapur",
    "nelamangala", "hoskote", "devanahalli", "chintamani", "gownipalli",
    "srinivaspur", "malur", "bangarpet", "mulbagal", "kolar gold fields",
    "k.g.f", "kgf", "bengaluru north", "bengaluru south",
)

LOCATION_ALIASES = {
    "कोलार": "Kolar", "ಕೋಲಾರ": "Kolar", "கோலார்": "Kolar",
    "बेंगलुरु": "Bengaluru", "ಬೆಂಗಳೂರು": "Bengaluru", "பெங்களூரு": "Bengaluru",
    "बेंगलूर": "Bengaluru", "ಬೆಂಗಳೂರ": "Bengaluru",
    "मैसूर": "Mysuru", "ಮೈಸೂರು": "Mysuru", "மைசூர்": "Mysuru",
    "तुमकुर": "Tumakuru", "ತುಮಕೂರು": "Tumakuru", "தும்கூர்": "Tumakuru",
    "मांड्या": "Mandya", "ಮಂಡ್ಯ": "Mandya", "மாண்டியா": "Mandya",
    "हासन": "Hassan", "ಹಾಸನ": "Hassan", "ஹாசன்": "Hassan",
    "चिक्कबल्लापुर": "Chikkaballapur", "ಚಿಕ್ಕಬಳ್ಳಾಪುರ": "Chikkaballapur", "சிக்கபள்ளாப்பூர்": "Chikkaballapur",
    "दावणगेरे": "Davanagere", "ದಾವಣಗೆರೆ": "Davanagere", "தாவணகெரே": "Davanagere",
    "बेलगावी": "Belagavi", "ಬೆಳಗಾವಿ": "Belagavi", "பெலகாவி": "Belagavi",
    "कलबुर्गी": "Kalaburagi", "ಕಲಬುರಗಿ": "Kalaburagi", "கலபுரகி": "Kalaburagi",
    "शिवमोग्गा": "Shivamogga", "ಶಿವಮೊಗ್ಗ": "Shivamogga", "சிவமொக்கா": "Shivamogga",
    "रायचूर": "Raichur", "ರಾಯಚೂರು": "Raichur", "ராய்ச்சூர்": "Raichur",
    "बल्लारी": "Ballari", "ಬಳ್ಳಾರಿ": "Ballari", "பெல்லாரி": "Ballari",
    "विजयपुर": "Vijayapura", "ವಿಜಯಪುರ": "Vijayapura", "விஜயபுரா": "Vijayapura",
    "चित्रदुर्ग": "Chitradurga", "ಚಿತ್ರದುರ್ಗ": "Chitradurga", "சித்ரதுர்கா": "Chitradurga",
    "उडुपी": "Udupi", "ಉಡುಪಿ": "Udupi", "உடுப்பி": "Udupi",
    "चामराजनगर": "Chamarajanagar", "ಚಾಮರಾಜನಗರ": "Chamarajanagar", "சாமராஜநகர்": "Chamarajanagar",
    "कोडगु": "Kodagu", "ಕೊಡಗು": "Kodagu", "கொடகு": "Kodagu",
    "कोप्पल": "Koppal", "ಕೊಪ್ಪಳ": "Koppal", "கொப்பல்": "Koppal",
    "गदग": "Gadag", "ಗದಗ": "Gadag", "கதக்": "Gadag",
    "हावेरी": "Haveri", "ಹಾವೇರಿ": "Haveri", "ஹாவேரி": "Haveri",
    "बागलकोट": "Bagalkot", "ಬಾಗಲಕೋಟೆ": "Bagalkot", "பாகல்கோட்": "Bagalkot",
    "बीदर": "Bidar", "ಬೀದರ್": "Bidar", "பிதார்": "Bidar",
    "यादगीर": "Yadgir", "ಯಾದಗಿರಿ": "Yadgir", "யாதகிரி": "Yadgir",
}

MONTHS = {
    "january": 1, "jan": 1,
    "february": 2, "feb": 2,
    "march": 3, "mar": 3,
    "april": 4, "apr": 4,
    "may": 5,
    "june": 6, "jun": 6,
    "july": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10,
    "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}

MONTH_ALIASES = {
    "जनवरी": 1, "फरवरी": 2, "मार्च": 3, "अप्रैल": 4, "मई": 5, "जून": 6,
    "जुलाई": 7, "अगस्त": 8, "सितंबर": 9, "अक्टूबर": 10, "नवंबर": 11, "दिसंबर": 12,
    "ಜನವರಿ": 1, "ಫೆಬ್ರವರಿ": 2, "ಮಾರ್ಚ್": 3, "ಏಪ್ರಿಲ್": 4, "ಮೇ": 5, "ಜೂನ್": 6,
    "ಜುಲೈ": 7, "ಆಗಸ್ಟ್": 8, "ಸೆಪ್ಟೆಂಬರ್": 9, "ಅಕ್ಟೋಬರ್": 10, "ನವೆಂಬರ್": 11, "ಡಿಸೆಂಬರ್": 12,
    "ஜனவரி": 1, "பிப்ரவரி": 2, "மார்ச்": 3, "ஏப்ரல்": 4, "மே": 5, "ஜூன்": 6,
    "ஜூலை": 7, "ஆகஸ்ட்": 8, "செப்டம்பர்": 9, "அக்டோபர்": 10, "நவம்பர்": 11, "டிசம்பர்": 12,
}

GROWING_HINTS = (
    "already", "have planted", "i planted", "i have sown", "already sown",
    "already planted", "is growing", "are growing", "growing",
    "हो गया", "लगा दिया", "बो दिया", "लगाया",
    "ನಾಟಿ ಮಾಡ", "ಬಿತ್ತ", "ನೆಟ್ಟ", "ಬೆಳೆಯುತ್ತ",
    "நட்டு", "விதைத்த", "வளர",
)

NUMBER_WORDS = {
    "half": 0.5, "one": 1.0, "two": 2.0, "three": 3.0, "four": 4.0,
    "five": 5.0, "six": 6.0, "seven": 7.0, "eight": 8.0, "nine": 9.0,
    "ten": 10.0,
}


def _to_float(raw: str) -> float | None:
    cleaned = (raw or "").strip().lower().replace(",", ".")
    if cleaned in NUMBER_WORDS:
        return NUMBER_WORDS[cleaned]
    try:
        value = float(cleaned)
        return value if 0 < value <= 500 else None
    except ValueError:
        return None


def _parse_area(text: str) -> float | None:
    lowered = text.lower()
    match = re.search(
        r"(\d+(?:[.,]\d+)?|half|one|two|three|four|five|six|seven|eight|nine|ten)"
        r"\s*(?:acres?|एकड़|एकड|ಎಕರೆ|ஏக்கர்|ஏக்கர)",
        lowered,
    )
    if match:
        return _to_float(match.group(1))

    match = re.search(
        r"(\d+(?:[.,]\d+)?)\s*(?:hectares?|ha\b|हेक्टेयर|ಹೆಕ್ಟೇರ್|ஹெக்டேர்)",
        lowered,
    )
    if match:
        value = _to_float(match.group(1))
        return round(value * 2.471, 2) if value else None

    match = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:gunta|gunte|ಗುಂಟೆ|ಗುಂಟ|குண்டே)", lowered)
    if match:
        value = _to_float(match.group(1))
        return round(value / 40.0, 3) if value else None
    return None


def _parse_location(text: str) -> str | None:
    lowered = text.lower()
    for alias, canonical in sorted(LOCATION_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        stem = alias[:-1] if alias.endswith("்") else alias
        if alias in text or (len(stem) >= 4 and stem in text):
            return canonical
    for name in sorted(KNOWN_LOCATIONS, key=len, reverse=True):
        if re.search(r"\b" + re.escape(name) + r"\b", lowered):
            return name.title()

    match = re.search(
        r"(?:in|at|from|near|में|के पास|ಇನ್|ಬಳಿ|இல்|அருகில்)\s+"
        r"([A-Za-z\u0900-\u0D7F][A-Za-z\u0900-\u0D7F .'-]{1,30})",
        text,
        flags=re.IGNORECASE,
    )
    if match:
        candidate = match.group(1).strip(" .,'-")
        words = [
            word for word in candidate.split()
            if word.lower() not in {
                "on", "with", "and", "my", "the", "a", "an",
                "morning", "evening", "afternoon", "night", "today", "tomorrow",
                "summer", "winter", "rainy", "monsoon", "field", "land", "plot",
            }
        ]
        candidate = " ".join(words[:3]).strip()
        if candidate and candidate.lower() not in MONTHS:
            return candidate.title()
    return None


def _parse_stage(text: str) -> str:
    lowered = text.lower()
    if any(hint in lowered for hint in GROWING_HINTS):
        return "growing"
    return "planning"


def _next_sowing_date(crop: CropInfo, today: date) -> date:
    months = crop.sowing_months or tuple(range(1, 13))
    for offset in range(0, 13):
        year = today.year + (today.month - 1 + offset) // 12
        month = (today.month - 1 + offset) % 12 + 1
        if month in months:
            if offset == 0:
                return today + timedelta(days=3)
            return date(year, month, 15)
    return today + timedelta(days=7)


def _parse_sowing_date(text: str, crop: CropInfo, today: date) -> date:
    lowered = text.lower()

    iso = re.search(r"\b(20\d{2})-(\d{1,2})-(\d{1,2})\b", lowered)
    if iso:
        try:
            return date(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))
        except ValueError:
            pass

    # "15 December", "Dec 15", "15th December"
    month_match = re.search(
        r"\b(\d{1,2})(?:st|nd|rd|th)?\s*(?:of\s+)?"
        r"(january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|"
        r"august|aug|september|sept|sep|october|oct|november|nov|december|dec)\b",
        lowered,
    )
    if not month_match:
        month_match = re.search(
            r"\b(january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|"
            r"august|aug|september|sept|sep|october|oct|november|nov|december|dec)"
            r"\s+(\d{1,2})(?:st|nd|rd|th)?\b",
            lowered,
        )
        if month_match:
            day, month = int(month_match.group(2)), MONTHS[month_match.group(1)]
        else:
            day, month = 0, 0
    else:
        day, month = int(month_match.group(1)), MONTHS[month_match.group(2)]

    if month:
        year = today.year
        candidate = date(year, month, max(1, day or 15))
        if candidate < today - timedelta(days=30):
            candidate = date(year + 1, month, max(1, day or 15))
        return candidate

    for phrase, days in (
        ("day after tomorrow", 2), ("परसों", 2), ("ನಾಡಿದ್ದು", 2), ("நாளை மறுநாள்", 2),
        ("tomorrow", 1), ("कल", 1), ("ನಾಳೆ", 1), ("நாளை", 1),
        ("today", 0), ("आज", 0), ("ಇಂದು", 0), ("இன்று", 0),
        ("next week", 7), ("अगले हफ्ते", 7), ("ಮುಂದಿನ ವಾರ", 7), ("அடுத்த வாரம்", 7),
        ("next month", 30), ("अगले महीने", 30), ("ಮುಂದಿನ ತಿಂಗಳು", 30), ("அடுத்த மாதம்", 30),
    ):
        if phrase in lowered:
            return today + timedelta(days=days)

    relative = re.search(r"(?:in|after)\s*(\d{1,3})\s*(?:days?|दिन|ದಿನ|நாட்கள்)", lowered)
    if not relative:
        relative = re.search(
            r"(\d{1,3})\s*(?:days?|दिन|ದಿನ|நாட்கள்)\s*(?:बाद|ನಂತರ|பிறகு)", lowered
        )
    if relative:
        return today + timedelta(days=int(relative.group(1)))

    for alias, month_num in MONTH_ALIASES.items():
        if alias in text:
            candidate = date(today.year, month_num, 15)
            if candidate < today - timedelta(days=30):
                candidate = date(today.year + 1, month_num, 15)
            return candidate

    # "December" alone -> mid-month in the next matching month.
    for name, month_num in MONTHS.items():
        if name in {"may", "march"} and not re.search(
            r"\b(?:in|by|during|of|from)\s+" + name + r"\b", lowered
        ):
            # "I may grow..." and "march" as a verb are not sowing dates.
            continue
        if re.search(r"\b" + name + r"\b", lowered):
            candidate = date(today.year, month_num, 15)
            return candidate if candidate >= today else date(today.year + 1, month_num, 15)

    return _next_sowing_date(crop, today)


def parse_heuristic(text: str, today: date | None = None) -> dict[str, Any]:
    today = today or date.today()
    raw = (text or "").strip()
    crop = match_crop(raw)
    return {
        "crop": crop.key if crop else None,
        "crop_key": crop.key if crop else None,
        "area_acres": _parse_area(raw),
        "location": _parse_location(raw),
        "stage": _parse_stage(raw),
        "sowing_date": _parse_sowing_date(raw, crop, today).isoformat() if crop else None,
        "source": "rules",
        "raw": raw,
    }


def _extract_json(raw: str) -> dict[str, Any] | None:
    cleaned = (raw or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
            return data if isinstance(data, dict) else None
        except json.JSONDecodeError:
            return None


async def parse_with_gemini(text: str, lang: str, today: date) -> dict[str, Any] | None:
    settings = get_settings()
    if not settings.gemini_api_key:
        return None

    from google import genai
    from google.genai import types

    prompt = (
        "Extract a farming plan from the farmer's message. "
        "Return only JSON with these keys:\n"
        '  "crop": English crop name or null\n'
        '  "area_acres": number or null\n'
        '  "location": Indian town/district name or null\n'
        '  "stage": "planning" or "growing"\n'
        '  "sowing_date": "YYYY-MM-DD" or null\n'
        f"Today is {today.isoformat()}. The message may be in English, Hindi, Kannada or Tamil.\n"
        f"Message: {text}"
    )
    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.1,
    )
    models = [settings.gemini_model, *settings.gemini_fallback_models]
    seen: set[str] = set()
    client = genai.Client(api_key=settings.gemini_api_key)

    for model in models:
        if not model or model in seen:
            continue
        seen.add(model)
        try:
            response = await asyncio.wait_for(
                client.aio.models.generate_content(model=model, contents=prompt, config=config),
                timeout=12.0,
            )
            data = _extract_json(getattr(response, "text", "") or "")
            if data:
                return data
            return None
        except Exception as exc:  # noqa: BLE001 - quota/network must never break the request
            message = str(exc)
            if "429" in message or "RESOURCE_EXHAUSTED" in message or "quota" in message.lower():
                continue
            return None
    return None


def _merge(heuristic: dict[str, Any], llm: dict[str, Any], today: date) -> dict[str, Any]:
    merged = dict(heuristic)

    crop = match_crop(str(llm.get("crop") or ""))
    if crop is None and llm.get("crop"):
        crop = crop_by_key(str(llm.get("crop") or ""))
    if crop:
        merged["crop"] = crop.key
        merged["crop_key"] = crop.key
    else:
        crop = crop_by_key(str(heuristic.get("crop") or ""))

    area = llm.get("area_acres")
    if isinstance(area, (int, float)) and 0 < float(area) <= 500:
        merged["area_acres"] = float(area)

    location = str(llm.get("location") or "").strip()
    if location and len(location) <= 40:
        merged["location"] = location.title()

    stage = str(llm.get("stage") or "").strip().lower()
    if stage in {"planning", "growing"}:
        merged["stage"] = stage

    sow = str(llm.get("sowing_date") or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", sow):
        merged["sowing_date"] = sow
    elif crop and not merged.get("sowing_date"):
        merged["sowing_date"] = _next_sowing_date(crop, today).isoformat()

    merged["source"] = "gemini"
    return merged


async def parse_farm_text(text: str, lang: str = "en") -> dict[str, Any]:
    today = date.today()
    cleaned = (text or "").strip()
    heuristic = parse_heuristic(cleaned, today)

    # The rules already understood the common "crop + acres + place" phrasing.
    if heuristic.get("crop") and heuristic.get("area_acres") and heuristic.get("location"):
        return heuristic

    llm = await parse_with_gemini(cleaned, lang, today)
    if llm:
        return _merge(heuristic, llm, today)
    return heuristic


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None
