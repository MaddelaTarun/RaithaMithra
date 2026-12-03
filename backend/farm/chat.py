"""Rule-based multilingual farm assistant.

Deterministic intent detection and slot filling so the behaviour is testable and
never invents farmer data. Gemini stays the general chat agent; this module only
answers questions grounded in the farmer's own farm records.

Confirmation state is process-local (`_PENDING`). A pending registration is a
short-lived follow-up flow, not farm data, so losing it on restart is safe.
"""

from __future__ import annotations

import re
from datetime import timedelta
from typing import Any

from backend.farm import catalog, intelligence, notifications
from backend.farm.service import FarmService, get_service, today

LANGS = ("en", "hi", "kn", "ta")
_PENDING: dict[int, dict[str, Any]] = {}

MESSAGES: dict[str, dict[str, str]] = {
    "need_crop": {
        "en": "Which crop did you plant? For example tomato, ragi or onion.",
        "hi": "आपने कौन सी फसल बोई? जैसे टमाटर, रागी या प्याज।",
        "kn": "ನೀವು ಯಾವ ಬೆಳೆ ಬಿತ್ತಿದ್ದೀರಿ? ಉದಾಹರಣೆಗೆ ಟೊಮೆಟೊ, ರಾಗಿ ಅಥವಾ ಈರುಳ್ಳಿ.",
        "ta": "நீங்கள் எந்த பயிர் விதைத்தீர்கள்? உதாரணமாக தக்காளி, கேழ்வரகு அல்லது வெங்காயம்.",
    },
    "need_area": {
        "en": "How much area is under {crop}? For example, two acres.",
        "hi": "{crop} कितने क्षेत्र में है? जैसे दो एकड़।",
        "kn": "{crop} ಎಷ್ಟು ವಿಸ್ತೀರ್ಣದಲ್ಲಿದೆ? ಉದಾಹರಣೆಗೆ ಎರಡು ಎಕರೆ.",
        "ta": "{crop} எவ்வளவு பரப்பளவில் உள்ளது? உதாரணமாக இரண்டு ஏக்கர்.",
    },
    "need_location": {
        "en": "Which village or town is your farm in? Weather advice needs a location.",
        "hi": "आपका खेत किस गाँव या शहर में है? मौसम सलाह के लिए स्थान जरूरी है।",
        "kn": "ನಿಮ್ಮ ಹೊಲ ಯಾವ ಗ್ರಾಮ ಅಥವಾ ಪಟ್ಟಣದಲ್ಲಿದೆ? ಹವಾಮಾನ ಸಲಹೆಗೆ ಸ್ಥಳ ಬೇಕು.",
        "ta": "உங்கள் நிலம் எந்த கிராமம் அல்லது நகரத்தில் உள்ளது? வானிலை ஆலோசனைக்கு இடம் தேவை.",
    },
    "confirm": {
        "en": "Please confirm: {crop}, {area} {unit}, in {field}, sown on {date}. Reply yes to save.",
        "hi": "पुष्टि करें: {crop}, {area} {unit}, {field} में, बुवाई {date}. सहेजने के लिए हाँ कहें।",
        "kn": "ದೃಢೀಕರಿಸಿ: {crop}, {area} {unit}, {field} ನಲ್ಲಿ, ಬಿತ್ತನೆ {date}. ಉಳಿಸಲು ಹೌದು ಎನ್ನಿ.",
        "ta": "உறுதிப்படுத்துங்கள்: {crop}, {area} {unit}, {field}ல், விதைப்பு {date}. சேமிக்க ஆம் எனுங்கள்.",
    },
    "saved_crop": {
        "en": "Saved. {crop} on {area} {unit} in {field}, day {days} after sowing. I will send stage and weather reminders.",
        "hi": "सहेजा गया। {field} में {crop}, {area} {unit}, बुवाई के {days} दिन बाद। चरण और मौसम की याद भेजूँगा।",
        "kn": "ಉಳಿಸಲಾಗಿದೆ. {field} ನಲ್ಲಿ {crop}, {area} {unit}, ಬಿತ್ತನೆಯ {days} ದಿನಗಳ ನಂತರ. ಹಂತ ಮತ್ತು ಹವಾಮಾನ ನೆನಪು ಕಳುಹಿಸುತ್ತೇನೆ.",
        "ta": "சேமிக்கப்பட்டது. {field}ல் {crop}, {area} {unit}, விதைத்த {days} நாட்களுக்குப் பிறகு. நிலை மற்றும் வானிலை நினைவூட்டல் அனுப்புவேன்.",
    },
    "cancelled": {
        "en": "Cancelled. Nothing was saved.",
        "hi": "रद्द किया गया। कुछ भी सहेजा नहीं गया।",
        "kn": "ರದ್ದುಗೊಳಿಸಲಾಗಿದೆ. ಏನೂ ಉಳಿಸಿಲ್ಲ.",
        "ta": "ரத்து செய்யப்பட்டது. எதுவும் சேமிக்கப்படவில்லை.",
    },
    "no_crop": {
        "en": "No active crop is registered yet. Add a crop in My Farm first.",
        "hi": "अभी कोई सक्रिय फसल दर्ज नहीं है। पहले My Farm में फसल जोड़ें।",
        "kn": "ಇನ್ನೂ ಯಾವುದೇ ಸಕ್ರಿಯ ಬೆಳೆ ದಾಖಲಾಗಿಲ್ಲ. ಮೊದಲು My Farm ನಲ್ಲಿ ಬೆಳೆ ಸೇರಿಸಿ.",
        "ta": "இன்னும் செயலில் உள்ள பயிர் பதிவாகவில்லை. முதலில் My Farmல் பயிர் சேர்க்கவும்.",
    },
    "stage_saved": {
        "en": "Saved. {crop} stage is now {stage}.",
        "hi": "सहेजा गया। {crop} अब {stage} चरण में है।",
        "kn": "ಉಳಿಸಲಾಗಿದೆ. {crop} ಈಗ {stage} ಹಂತದಲ್ಲಿದೆ.",
        "ta": "சேமிக்கப்பட்டது. {crop} இப்போது {stage} நிலையில் உள்ளது.",
    },
    "stage_unknown": {
        "en": "I could not match that growth stage. {crop} is currently at {stage}.",
        "hi": "यह विकास चरण समझ नहीं आया। {crop} अभी {stage} चरण में है।",
        "kn": "ಆ ಬೆಳವಣಿಗೆ ಹಂತವನ್ನು ಗುರುತಿಸಲಾಗಲಿಲ್ಲ. {crop} ಈಗ {stage} ಹಂತದಲ್ಲಿದೆ.",
        "ta": "அந்த வளர்ச்சி நிலையை அடையாளம் காண முடியவில்லை. {crop} இப்போது {stage} நிலையில் உள்ளது.",
    },
    "obs_saved": {
        "en": "Recorded for {crop}: {kind}. {action}",
        "hi": "{crop} के लिए दर्ज: {kind}. {action}",
        "kn": "{crop} ಗಾಗಿ ದಾಖಲಿಸಲಾಗಿದೆ: {kind}. {action}",
        "ta": "{crop}க்கு பதிவு செய்யப்பட்டது: {kind}. {action}",
    },
    "irrigation": {
        "en": "For {crop} at {stage} (day {days}): {action} Reason: {reason}",
        "hi": "{crop}, {stage} चरण (दिन {days}): {action} कारण: {reason}",
        "kn": "{crop}, {stage} ಹಂತ (ದಿನ {days}): {action} ಕಾರಣ: {reason}",
        "ta": "{crop}, {stage} நிலை (நாள் {days}): {action} காரணம்: {reason}",
    },
    "next_action": {
        "en": "{crop} is at {stage}, day {days}. {action} Next expected: {next}.",
        "hi": "{crop} {stage} चरण में है, दिन {days}. {action} अगला अनुमानित चरण: {next}.",
        "kn": "{crop} {stage} ಹಂತದಲ್ಲಿದೆ, ದಿನ {days}. {action} ಮುಂದಿನ ನಿರೀಕ್ಷಿತ ಹಂತ: {next}.",
        "ta": "{crop} {stage} நிலையில் உள்ளது, நாள் {days}. {action} அடுத்த எதிர்பார்க்கப்படும் நிலை: {next}.",
    },
    "alerts_none": {
        "en": "No farm alerts right now. I will notify you when a stage or weather check is due.",
        "hi": "अभी कोई खेत अलर्ट नहीं है। चरण या मौसम जाँच का समय आने पर सूचित करूँगा।",
        "kn": "ಈಗ ಯಾವುದೇ ಹೊಲ ಎಚ್ಚರಿಕೆ ಇಲ್ಲ. ಹಂತ ಅಥವಾ ಹವಾಮಾನ ಪರಿಶೀಲನೆ ಬಂದಾಗ ತಿಳಿಸುತ್ತೇನೆ.",
        "ta": "இப்போது பண்ணை எச்சரிக்கைகள் இல்லை. நிலை அல்லது வானிலை சரிபார்ப்பு வரும்போது தெரிவிப்பேன்.",
    },
    "alerts": {
        "en": "You have {count} farm alerts. Latest: {title}. {message}",
        "hi": "आपके {count} खेत अलर्ट हैं। नवीनतम: {title}. {message}",
        "kn": "ನಿಮಗೆ {count} ಹೊಲ ಎಚ್ಚರಿಕೆಗಳಿವೆ. ಇತ್ತೀಚಿನದು: {title}. {message}",
        "ta": "உங்களுக்கு {count} பண்ணை எச்சரிக்கைகள் உள்ளன. சமீபத்தியது: {title}. {message}",
    },
    "location_saved": {
        "en": "Saved. Farm location is {location}. Weather advice will use this place.",
        "hi": "सहेजा गया। खेत का स्थान {location} है। मौसम सलाह इसी स्थान का उपयोग करेगी।",
        "kn": "ಉಳಿಸಲಾಗಿದೆ. ಹೊಲದ ಸ್ಥಳ {location}. ಹವಾಮಾನ ಸಲಹೆ ಈ ಸ್ಥಳ ಬಳಸುತ್ತದೆ.",
        "ta": "சேமிக்கப்பட்டது. பண்ணை இடம் {location}. வானிலை ஆலோசனை இந்த இடத்தைப் பயன்படுத்தும்.",
    },
    "need_crop_match": {
        "en": "You have more than one active crop. Which one: {options}?",
        "hi": "आपकी एक से अधिक सक्रिय फसलें हैं। कौन सी: {options}?",
        "kn": "ನಿಮಗೆ ಒಂದಕ್ಕಿಂತ ಹೆಚ್ಚು ಸಕ್ರಿಯ ಬೆಳೆಗಳಿವೆ. ಯಾವುದು: {options}?",
        "ta": "உங்களுக்கு ஒன்றுக்கு மேற்பட்ட செயலில் உள்ள பயிர்கள் உள்ளன. எது: {options}?",
    },
    "sowing_saved": {
        "en": "Saved. {crop} sowing date is {date}, day {days} after sowing.",
        "hi": "सहेजा गया। {crop} की बुवाई तिथि {date} है, बुवाई के {days} दिन बाद।",
        "kn": "ಉಳಿಸಲಾಗಿದೆ. {crop} ಬಿತ್ತನೆ ದಿನಾಂಕ {date}, ಬಿತ್ತನೆಯ {days} ದಿನಗಳ ನಂತರ.",
        "ta": "சேமிக்கப்பட்டது. {crop} விதைப்பு தேதி {date}, விதைத்த {days} நாட்களுக்குப் பிறகு.",
    },
    "weather_failed": {
        "en": "Live weather is unavailable right now, so I will not guess. {action}",
        "hi": "अभी मौसम डेटा उपलब्ध नहीं है, इसलिए अनुमान नहीं लगाऊँगा। {action}",
        "kn": "ಈಗ ಹವಾಮಾನ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ, ಹಾಗಾಗಿ ಊಹಿಸುವುದಿಲ್ಲ. {action}",
        "ta": "இப்போது வானிலை தரவு இல்லை, எனவே ஊகிக்க மாட்டேன். {action}",
    },
    "need_date": {
        "en": "On which date did you plant {crop}? For example today, yesterday, or 2026-11-15.",
        "hi": "आपने {crop} किस तारीख को बोई? जैसे आज, कल, या 2026-11-15।",
        "kn": "ನೀವು {crop} ಯಾವ ದಿನಾಂಕದಂದು ನೆಟ್ಟಿದ್ದೀರಿ? ಉದಾಹರಣೆಗೆ ಇಂದು, ನಿನ್ನೆ, ಅಥವಾ 2026-11-15.",
        "ta": "நீங்கள் {crop} எந்த தேதியில் நட்டீர்கள்? உதாரணமாக இன்று, நேற்று, அல்லது 2026-11-15.",
    },
    "default_field": {"en": "Field 1", "hi": "खेत 1", "kn": "ಹೊಲ 1", "ta": "நிலம் 1"},
}

_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "half": 0.5, "एक": 1, "दो": 2, "तीन": 3,
    "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಆರು": 6, "ಏಳು": 7,
    "ಎಂಟು": 8, "ಒಂಬತ್ತು": 9, "ಹತ್ತು": 10,
    "ஒன்று": 1, "இரண்டு": 2, "மூன்று": 3, "நான்கு": 4, "ஐந்து": 5, "ஆறு": 6,
    "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10,
}

_UNITS = {
    "acres": ("acre", "acres", "एकड़", "एकर", "ಎಕರೆ", "ஏக்கர்"),
    "hectares": ("hectare", "hectares", "हेक्टेयर", "ಹೆಕ್ಟೇರ್", "ஹெக்டேர்"),
    "guntas": ("gunta", "guntas", "गुंटा", "ಗುಂಟೆ", "குண்டா"),
}
_UNIT_LOOKUP = {token.lower(): unit for unit, tokens in _UNITS.items() for token in tokens}

_STAGE_WORDS = {
    "sowing": ("sowing", "sowed", "बुवाई", "बोया", "बोई", "ಬಿತ್ತನೆ", "விதைப்பு"),
    "germination": ("germinat", "अंकुर", "ಮೊಳಕೆ", "முளை"),
    "seedling_establishment": ("seedling", "transplant", "रोपाई", "ಸಸಿ", "நாற்று"),
    "vegetative_growth": ("vegetative", "वृद्धि", "बढ़वार", "ಬೆಳವಣಿಗೆ", "வளர்ச்சி"),
    "flowering": ("flower", "फूल", "ಹೂವ", "பூ"),
    "fruiting": ("fruit", "फल", "ಹಣ್ಣು", "காய்", "பழ"),
    "maturity": ("matur", "पक्व", "पक ", "ಪಕ್ವ", "முதிர்"),
    "harvesting": ("harvest", "कटाई", "ಕೊಯ್ಲು", "அறுவடை"),
}

_OBSERVATION_WORDS = (
    ("yellow_leaves", ("yellow", "पीला", "पीली", "ಹಳದಿ", "மஞ்சள்")),
    ("pest", ("pest", "insect", "worm", "borer", "कीट", "कीड़ा", "ಕೀಟ", "பூச்சி")),
    ("disease", ("disease", "blight", "rot", "रोग", "रोग", "ರೋಗ", "நோய்")),
    ("damage", ("damage", "नुकसान", "ಹಾನಿ", "சேதம்")),
    ("soil_moisture", ("moisture", "नमी", "ತೇವ", "ஈரப்பத")),
    ("irrigation", ("irrigation", "सिंचाई", "ನೀರಾವರಿ", "நீர்ப்பாசன")),
    ("flowering", ("flower", "फूल", "ಹೂವ", "பூ")),
    ("fruiting", ("fruit", "फल", "ಹಣ್ಣು", "காய்")),
    ("growth", ("growth", "वृद्धि", "बढ़वार", "ಬೆಳವಣಿಗೆ", "வளர்ச்சி")),
)

_REGISTER_WORDS = (
    "planted", "plant ", "sowed", "sow ", "transplant", "बोया", "बोई", "लगाया", "रोपाई",
    "ಬಿತ್ತ", "ನಾಟಿ", "விதைத்த", "நட்ட",
)
_ALERT_WORDS = ("alert", "notification", "अलर्ट", "सूचना", "ಎಚ್ಚರಿಕೆ", "அறிவிப்பு")
_IRRIGATION_WORDS = ("irrigat", "सिंचाई", "ಪಾನಿ", "ನೀರಾವರಿ", "நீர்ப்பாசன", "தண்ணீர்")
_NEXT_WORDS = ("what should i do next", "next step", "अब क्या करूं", "अब क्या करें",
               "ಮುಂದೆ ಏನು", "அடுத்து என்ன")
_LOCATION_WORDS = ("farm is in", "farm is at", "my farm is in", "my farm is at",
                   "जमीन", "खेत", "जಮೀನು", "ಜಮೀನು", "நிலம்")

_YES = {"yes", "yeah", "yep", "ok", "okay", "save", "confirm", "sure", "haan", "han",
        "हाँ", "हां", "ठीक", "सही", "ಸರಿ", "ಹೌದು", "ஆம்", "சரி", "ஒப்பு"}
_NO = {"no", "nope", "cancel", "stop", "नहीं", "नही", "रद्द", "ಬೇಡ", "ರದ್ದು", "இல்லை", "வேண்டாம்"}


def _t(lang: str, key: str, **values: Any) -> str:
    table = MESSAGES[key]
    return table.get(lang, table["en"]).format(**values)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _to_number(token: str) -> float | None:
    clean = token.strip(".,!?;:")
    try:
        return float(clean)
    except ValueError:
        return _NUMBERS.get(clean)


def _area(text: str) -> tuple[float | None, str | None]:
    words = re.findall(r"[^\s,.;!?]+", text)
    for index, word in enumerate(words):
        unit = _UNIT_LOOKUP.get(word.lower())
        if not unit:
            continue
        for back in range(index - 1, max(-1, index - 4), -1):
            number = _to_number(words[back])
            if number:
                return number, unit
    return None, None


def _extract_date(text: str) -> str | None:
    iso = re.search(r"\b(20\d{2})-(\d{1,2})-(\d{1,2})\b", text)
    if iso:
        try:
            from datetime import date as _date
            return _date(int(iso.group(1)), int(iso.group(2)), int(iso.group(3))).isoformat()
        except ValueError:
            return None
    dmy = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](20\d{2})\b", text)
    if dmy:
        try:
            from datetime import date as _date
            return _date(int(dmy.group(3)), int(dmy.group(2)), int(dmy.group(1))).isoformat()
        except ValueError:
            return None
    return None


def _days_ago(text: str) -> int | None:
    if any(w in text for w in ("yesterday", "कल", "ನಿನ್ನೆ", "நேற்று")):
        return 1
    if any(w in text for w in ("today", "आज", "ಇಂದು", "இன்று")):
        return 0
    match = re.search(r"(\d+(?:\.\d+)?)\s*(?:days?|din|दिन|ದಿನ|நாட்)", text)
    if match:
        return int(float(match.group(1)))
    for word, number in _NUMBERS.items():
        if re.search(rf"\b{re.escape(word)}\s*(?:days?|din)\b", text):
            return int(number)
    return None


def _crop(text: str) -> dict[str, Any] | None:
    for crop in catalog.catalog()["crops"]:
        names = [crop["id"], crop["name"].lower(), *[a.lower() for a in crop.get("aliases", [])]]
        if any(name and name in text for name in names):
            return crop
    return None


def _stage(text: str, crop_key: str | None) -> str | None:
    allowed = catalog.stage_keys(crop_key)
    for stage, words in _STAGE_WORDS.items():
        if stage in allowed and any(word in text for word in words):
            return stage
    return None


def _observation_kind(text: str) -> str | None:
    for kind, words in _OBSERVATION_WORDS:
        if any(word in text for word in words):
            return kind
    return None


def _extract_location(text: str) -> str | None:
    match = re.search(
        r"(?:farm (?:is )?(?:in|at)|i am in|we are in|\bin|\bat)\s+([A-Za-z][A-Za-z '-]{1,40}?)(?=\s+(?:yesterday|today|last|for|with|and|on)\b|[.,!?]|$)",
        text, re.I,
    )
    if match:
        cand = match.group(1).strip(" .")
        if cand.lower() not in {"the", "my", "this", "a", "an", "field", "farm", "days", "weeks"}:
            return cand
    words = text.split()
    for index, word in enumerate(words):
        # shortcut: Indian-script place names are recovered by suffix stripping, upgrade to NER if place accuracy matters
        for suffix in ("ದಲ್ಲಿದೆ", "ದಲ್ಲಿ", "இலுள்ளது", "இல்"):
            if word.endswith(suffix) and len(word) > len(suffix) + 1:
                return word[: -len(suffix)]
        if word in {"में", "இல்"} and index > 0:
            return words[index - 1]
    return None


def _is_yes(text: str) -> bool:
    return bool(set(_normalize(text).split()) & _YES)


def _is_no(text: str) -> bool:
    return bool(set(_normalize(text).split()) & _NO)


def detect_intent(text: str) -> str:
    """Classify a farmer message without touching the database."""
    clean = _normalize(text)
    if not clean:
        return "unknown"
    if any(word in clean for word in _ALERT_WORDS):
        return "alerts"
    if any(word in clean for word in _NEXT_WORDS):
        return "next_action"
    if any(word in clean for word in _IRRIGATION_WORDS) and ("?" in clean or "when" in clean or "कब" in clean):
        return "irrigation"
    if any(word in clean for word in _LOCATION_WORDS) and (
        " in " in clean or "में" in clean or "ದಲ್ಲಿ" in clean or "இல்" in clean
    ):
        return "location"
    if _observation_kind(clean) and not any(word in clean for word in ("started", "stage", "शुरू", "ಹಂತ", "நிலை")):
        return "observation"
    if any(word in clean for word in _REGISTER_WORDS) or _area(clean)[0]:
        return "register_crop"
    if _stage(clean, None):
        return "stage"
    if _days_ago(clean) is not None:
        return "register_crop"
    return "unknown"


def _fmt(number: float | None) -> str:
    if number is None:
        return "-"
    return str(int(number)) if float(number).is_integer() else str(number)


def _field_label(service: FarmService, farmer_id: int, lang: str) -> tuple[str, int | None]:
    fields = service.list_fields(farmer_id)
    if fields:
        return fields[0]["name"], fields[0]["id"]
    return _t(lang, "default_field"), None


def _pick_cycle(service: FarmService, farmer_id: int, text: str) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    cycles = service.list_cycles(farmer_id)
    if not cycles:
        return None, []
    crop = _crop(text)
    if crop:
        matched = [c for c in cycles if c.get("crop_key") == crop["id"]]
        if len(matched) == 1:
            return matched[0], cycles
        if matched:
            return matched[0], cycles
    return (cycles[0] if len(cycles) == 1 else None), cycles


def _ensure_field(service: FarmService, farmer: dict[str, Any], lang: str,
                  location: str | None, area: float | None, unit: str | None) -> dict[str, Any]:
    fields = service.list_fields(farmer["id"])
    if fields:
        return fields[0]
    farms = service.list_farms(farmer["id"])
    if farms:
        farm = farms[0]
    else:
        name = f"{location} farm" if location else "My farm"
        farm = service.create_farm(farmer["id"], name, location, None, None)
    return service.create_field(farm["id"], _t(lang, "default_field"), area, unit or "acres", None, None)


def _draft(text: str) -> dict[str, Any]:
    area, unit = _area(text)
    crop = _crop(text)
    days = _days_ago(text)
    sowing_date = _extract_date(text)
    if not sowing_date and days is not None:
        sowing_date = (today() - timedelta(days=days)).isoformat()
    return {
        "crop_name": crop["name"] if crop else None,
        "crop_key": crop["id"] if crop else None,
        "variety": None,
        "area": area,
        "area_unit": unit,
        "days": days,
        "sowing_date": sowing_date,
        "stage": _stage(text, crop["id"] if crop else None),
        "location": _extract_location(text),
    }


def _merge(draft: dict[str, Any], text: str, existing: dict[str, Any]) -> dict[str, Any]:
    extra = _draft(text)
    merged = dict(existing)
    for key in ("crop_name", "crop_key", "area", "area_unit", "days", "sowing_date", "stage", "location"):
        if extra.get(key) is not None:
            merged[key] = extra[key]
    clean = text.strip(" .,!?")
    if not merged.get("crop_name") and clean and len(clean.split()) <= 3 and not _area(text)[0] and _days_ago(text) is None and not _extract_date(text):
        merged["crop_name"] = clean.title()
    elif merged.get("crop_name") and merged.get("area") and merged.get("sowing_date") and not merged.get("location") and clean and len(clean.split()) <= 4 and not _is_yes(clean) and not _is_no(clean):
        merged["location"] = clean.title()
    return merged


def _location_of(service: FarmService, farmer: dict[str, Any]) -> str | None:
    if farmer.get("location_name"):
        return farmer["location_name"]
    farms = service.list_farms(farmer["id"])
    return farms[0].get("location_name") if farms else None


def _registration_turn(service: FarmService, farmer: dict[str, Any], lang: str,
                       draft: dict[str, Any]) -> dict[str, Any]:
    draft = dict(draft)
    if not draft.get("crop_name"):
        _PENDING[farmer["id"]] = draft
        return _reply(_t(lang, "need_crop"), "register_crop", needs_confirmation=False, draft=draft)
    if not draft.get("area"):
        _PENDING[farmer["id"]] = draft
        return _reply(_t(lang, "need_area", crop=draft["crop_name"]), "register_crop", needs_confirmation=False, draft=draft)
    if not draft.get("sowing_date"):
        _PENDING[farmer["id"]] = draft
        return _reply(_t(lang, "need_date", crop=draft["crop_name"]), "register_crop", needs_confirmation=False, draft=draft)
    location = draft.get("location") or _location_of(service, farmer)
    if not location:
        _PENDING[farmer["id"]] = draft
        return _reply(_t(lang, "need_location"), "register_crop", needs_confirmation=False, draft=draft)
    draft["location"] = location
    field_name, _ = _field_label(service, farmer["id"], lang)
    sowing = draft["sowing_date"]
    draft["unit"] = draft.get("area_unit") or "acres"
    _PENDING[farmer["id"]] = {"action": "confirm", "draft": draft}
    return _reply(
        _t(lang, "confirm", crop=draft["crop_name"], area=_fmt(draft["area"]), unit=draft["unit"],
           field=field_name, date=sowing),
        "register_crop", needs_confirmation=True, draft=draft,
    )


def _reply(text: str, intent: str, needs_confirmation: bool = False, **data: Any) -> dict[str, Any]:
    result = {
        "text": text,
        "intent": intent,
        "needs_confirmation": needs_confirmation,
        "sources": [],
        "source_urls": [],
        "confidence": 0.9,
        "saved": False,
        "data": data or {},
    }
    return result


def _commit(service: FarmService, farmer: dict[str, Any], lang: str, draft: dict[str, Any]) -> dict[str, Any]:
    location = draft.get("location") or _location_of(service, farmer)
    field = _ensure_field(service, farmer, lang, location, draft.get("area"), draft.get("area_unit"))
    cycle = service.create_cycle(
        field["id"], draft["crop_name"], draft.get("variety"), draft.get("area"),
        draft.get("unit") or draft.get("area_unit") or "acres", draft["sowing_date"],
        draft.get("stage") or "sowing", None,
    )
    if location and not farmer.get("location_name"):
        with service._conn() as conn:
            conn.execute("UPDATE farmers SET location_name = ? WHERE id = ?", (location, farmer["id"]))
        farms = service.list_farms(farmer["id"])
        if farms and not farms[0].get("location_name"):
            service.update_farm(farms[0]["id"], location_name=location)
    days = intelligence.days_after_sowing(cycle)
    result = _reply(
        _t(lang, "saved_crop", crop=cycle["crop_name"], area=_fmt(draft.get("area")),
           unit=cycle.get("area_unit") or "acres", field=field["name"], days=days),
        "register_crop", saved=True, crop_id=cycle["id"], field_id=field["id"],
    )
    result["confidence"] = 1.0
    return result


async def _irrigation_answer(service: FarmService, cycle: dict[str, Any], lang: str) -> dict[str, Any]:
    field = next((f for f in service.list_fields(cycle["farmer_id"]) if f["id"] == cycle["field_id"]), None)
    weather = None
    if field:
        try:
            weather = await intelligence.field_weather(service, field)
        except Exception:
            weather = None
    soil = service.list_soil_records(cycle["field_id"])
    recs = intelligence.recommendations_for_cycle(cycle, weather if weather and not weather.get("error") else None, soil)
    rec = next((r for r in recs if r["category"] == "irrigation"), recs[0] if recs else None)
    stage = catalog.stage_label(cycle.get("stage"), cycle.get("crop_key"))
    if rec is None:
        return _reply(_t(lang, "weather_failed", action=_t(lang, "no_crop")), "irrigation")
    if weather and weather.get("error"):
        text = _t(lang, "weather_failed", action=f"{rec['action']} {rec['reason']}")
    else:
        text = _t(lang, "irrigation", crop=cycle["crop_name"], stage=stage,
                  days=intelligence.days_after_sowing(cycle), action=rec["action"], reason=rec["reason"])
    result = _reply(text, "irrigation", sources=[{"title": "Farm advisory", "url": u} for u in rec["source_urls"]])
    result["source_urls"] = rec["source_urls"]
    result["confidence"] = rec["confidence"]
    return result


async def _next_answer(service: FarmService, cycle: dict[str, Any], lang: str) -> dict[str, Any]:
    field = next((f for f in service.list_fields(cycle["farmer_id"]) if f["id"] == cycle["field_id"]), None)
    weather = None
    if field:
        try:
            weather = await intelligence.field_weather(service, field)
        except Exception:
            weather = None
    soil = service.list_soil_records(cycle["field_id"])
    recs = intelligence.recommendations_for_cycle(cycle, weather if weather and not weather.get("error") else None, soil)
    rec = recs[0] if recs else None
    stage = catalog.stage_label(cycle.get("stage"), cycle.get("crop_key"))
    next_key = catalog.next_stage(cycle.get("stage"), cycle.get("crop_key"))
    next_label = catalog.stage_label(next_key, cycle.get("crop_key")) if next_key else stage
    action = rec["action"] if rec else "Check the crop in the field and record what you see."
    text = _t(lang, "next_action", crop=cycle["crop_name"], stage=stage,
              days=intelligence.days_after_sowing(cycle), action=action, next=next_label)
    result = _reply(text, "next_action", sources=[])
    if rec:
        result["source_urls"] = rec["source_urls"]
        result["sources"] = [{"title": "Farm advisory", "url": u} for u in rec["source_urls"]]
        result["confidence"] = rec["confidence"]
    result["data"] = {"crop_id": cycle["id"], "recommendations": recs}
    return result


async def handle(service: FarmService, farmer: dict[str, Any], lang: str, text: str) -> dict[str, Any]:
    """Answer one farm message. Returns a stable dict consumed by the API and agent."""
    lang = lang if lang in LANGS else (farmer.get("language") or "en")
    clean = _normalize(text)
    farmer_id = farmer["id"]
    pending = _PENDING.get(farmer_id)

    if pending and pending.get("action") == "confirm":
        if _is_yes(clean):
            _PENDING.pop(farmer_id, None)
            return _commit(service, farmer, lang, pending["draft"])
        if _is_no(clean):
            _PENDING.pop(farmer_id, None)
            return _reply(_t(lang, "cancelled"), "register_crop")
        return _reply(
            _t(lang, "confirm", crop=pending["draft"]["crop_name"],
               area=_fmt(pending["draft"].get("area")), unit=pending["draft"].get("unit", "acres"),
               field=_field_label(service, farmer_id, lang)[0], date=pending["draft"]["sowing_date"]),
            "register_crop", needs_confirmation=True,
        )
    if pending:
        draft = _merge(pending, clean, pending)
        intent = detect_intent(clean)
        if intent == "location":
            location = _extract_location(clean)
            if location:
                draft["location"] = location
        return _registration_turn(service, farmer, lang, draft)

    intent = detect_intent(clean)

    if intent == "location":
        location = _extract_location(clean)
        if not location:
            return _reply(_t(lang, "need_location"), "location")
        with service._conn() as conn:
            conn.execute("UPDATE farmers SET location_name = ? WHERE id = ?", (location, farmer_id))
        farms = service.list_farms(farmer_id)
        if farms:
            service.update_farm(farms[0]["id"], location_name=location)
        return _reply(_t(lang, "location_saved", location=location), "location", saved=True,
                      data={"location": location})

    if intent == "alerts":
        notes = notifications.list_notifications(service, farmer_id)
        if not notes:
            return _reply(_t(lang, "alerts_none"), "alerts")
        latest = notes[0]
        return _reply(
            _t(lang, "alerts", count=len(notes), title=latest["title"], message=latest["message"]),
            "alerts", data={"notifications": notes[:10]},
        )

    if intent in {"irrigation", "next_action"}:
        cycle, cycles = _pick_cycle(service, farmer_id, clean)
        if not cycle:
            if cycles:
                options = ", ".join(sorted({c["crop_name"] for c in cycles}))
                return _reply(_t(lang, "need_crop_match", options=options), "need_crop")
            return _reply(_t(lang, "no_crop"), intent)
        if intent == "irrigation":
            return await _irrigation_answer(service, cycle, lang)
        return await _next_answer(service, cycle, lang)

    if intent == "stage":
        cycle, cycles = _pick_cycle(service, farmer_id, clean)
        if not cycle:
            if cycles:
                options = ", ".join(sorted({c["crop_name"] for c in cycles}))
                return _reply(_t(lang, "need_crop_match", options=options), "need_crop")
            return _reply(_t(lang, "no_crop"), "stage")
        stage = _stage(clean, cycle.get("crop_key"))
        if not stage:
            return _reply(_t(lang, "stage_unknown", crop=cycle["crop_name"],
                              stage=catalog.stage_label(cycle.get("stage"), cycle.get("crop_key"))), "stage")
        updated = service.update_stage(cycle["id"], stage, source="voice",
                                       note=text.strip()[:240])
        return _reply(_t(lang, "stage_saved", crop=updated["crop_name"],
                          stage=catalog.stage_label(stage, updated.get("crop_key"))),
                      "stage", saved=True, data={"crop_id": cycle["id"], "stage": stage})

    if intent == "observation":
        cycle, cycles = _pick_cycle(service, farmer_id, clean)
        if not cycle:
            if cycles:
                options = ", ".join(sorted({c["crop_name"] for c in cycles}))
                return _reply(_t(lang, "need_crop_match", options=options), "need_crop")
            return _reply(_t(lang, "no_crop"), "observation")
        kind = _observation_kind(clean) or "general"
        observation = service.add_observation(farmer_id, cycle["field_id"], cycle["id"], kind,
                                              text.strip()[:500], None, None, None, lang)
        rec = intelligence.observation_recommendation(cycle, kind, text, None)
        service.save_recommendation(farmer_id, cycle["field_id"], cycle["id"], rec,
                                    f"obs:{observation['id']}")
        notifications.notify_observation(service, cycle, kind, observation["id"],
                                         rec["source_urls"], rec["confidence"])
        result = _reply(
            _t(lang, "obs_saved", crop=cycle["crop_name"],
               kind=kind.replace("_", " "), action=rec["action"]),
            "observation", saved=True,
            data={"crop_id": cycle["id"], "observation_id": observation["id"]},
        )
        result["source_urls"] = rec["source_urls"]
        result["sources"] = [{"title": "Farm advisory", "url": u} for u in rec["source_urls"]]
        result["confidence"] = rec["confidence"]
        return result

    if intent == "register_crop":
        draft = _draft(clean)
        if draft["area"] is None and draft["days"] is not None and draft["crop_name"] is None:
            cycle, cycles = _pick_cycle(service, farmer_id, clean)
            if cycle:
                sowing = (today() - timedelta(days=draft["days"])).isoformat()
                updated = service.update_cycle(cycle["id"], sowing_date=sowing)
                return _reply(_t(lang, "sowing_saved", crop=updated["crop_name"], date=sowing,
                                  days=draft["days"]), "register_crop", saved=True,
                              data={"crop_id": cycle["id"]})
        return _registration_turn(service, farmer, lang, draft)

    return _reply(_t(lang, "need_crop"), "unknown")


async def maybe_handle(text: str, lang: str = "en") -> dict[str, Any] | None:
    """Route a general chat message to farm chat when it clearly matches and one farmer exists."""
    if detect_intent(text) == "unknown":
        return None
    service = get_service()
    farmers = service.list_farmers()
    if len(farmers) != 1:
        return None
    return await handle(service, farmers[0], lang, text)


def reset_pending() -> None:
    """Clear in-memory confirmation state (tests)."""
    _PENDING.clear()


def pending_for(farmer_id: int) -> dict[str, Any] | None:
    return _PENDING.get(farmer_id)
