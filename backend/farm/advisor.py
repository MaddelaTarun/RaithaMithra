"""Deterministic, weather-grounded answers about a farmer's registered plot."""

from __future__ import annotations

import re
import time
from datetime import date, timedelta
from typing import Any

from backend.farm import storage
from backend.farm.crops import crop_by_key, crop_display_name, match_crop
from backend.farm.parser import parse_date
from backend.farm.planner import MONTH_NAMES, month_range
from backend.tools.weather import get_weather_forecast

TEXT = {
    "en": {
        "water_rain": "Assuming you mean your {crop} plot in {location}: rain is likely on {rain_day} ({rain_mm} mm). You can skip watering today. If the rain does not come, water on {dry_day} morning.",
        "water_dry": "For your {crop} plot in {location}, no rain is expected in the next three days. Please water it today or tomorrow morning.",
        "water_unknown": "For your {crop} plot in {location}, I could not check the weather right now. Feel the soil: if it is dry, water it this morning.",
        "spray_no": "For your {crop} plot in {location}, do not spray today. {reason} The next safe time is early morning, 6 to 9 AM, on a dry day.",
        "spray_yes": "For your {crop} plot in {location}, the weather is dry and calm. You can spray today in the early morning, 6 to 9 AM.",
        "spray_unknown": "For your {crop} plot in {location}, I could not check the weather. Do not spray if it is windy or rainy; spray early morning.",
        "sow": "For your {crop} plot in {location}, the best sowing window is {months}. {weather} Prepare the field and sow in the morning.",
        "sow_rain": "Rain is expected on {rain_day}, so sow after it.",
        "sow_dry": "No rain is expected soon, so irrigate the field lightly before sowing.",
        "sow_unknown": "Check the sky and soil moisture before sowing.",
        "no_plot": "I do not know your plot yet. Open My Farm and tell me what you are growing, in your own words.",
        "general": "Your {crop} plot in {location} is registered. Ask me 'should I water' or 'should I spray'.",
        "reason_rain": "Rain is likely on {rain_day}.",
        "reason_wind": "Strong wind is expected today.",
        "reason_bad": "The weather is not suitable today.",
    },
    "hi": {
        "water_rain": "मान लीजिए आप {location} में अपनी {crop} की फसल के बारे में पूछ रहे हैं: {rain_day} को बारिश की संभावना है ({rain_mm} मिमी)। आज पानी देने की जरूरत नहीं है। अगर बारिश न हो, तो {dry_day} सुबह पानी दें।",
        "water_dry": "{location} में आपकी {crop} की फसल के लिए अगले तीन दिन बारिश की संभावना नहीं है। कृपया आज या कल सुबह पानी दें।",
        "water_unknown": "{location} में आपकी {crop} की फसल के लिए मौसम अभी नहीं देख पाया। मिट्टी को छूकर देखें: सूखी हो तो आज सुबह पानी दें।",
        "spray_no": "{location} में आपकी {crop} की फसल पर आज छिड़काव न करें। {reason} अगली सुरक्षित सुबह 6 से 9 बजे, सूखे दिन है।",
        "spray_yes": "{location} में आपकी {crop} की फसल के लिए मौसम सूखा और शांत है। आज सुबह 6 से 9 बजे छिड़काव कर सकते हैं।",
        "spray_unknown": "{location} में आपकी {crop} की फसल के लिए मौसम नहीं देख पाया। तेज हवा या बारिश हो तो छिड़काव न करें; सुबह जल्दी करें।",
        "sow": "{location} में आपकी {crop} की फसल के लिए बुवाई का सही समय {months} है। {weather} खेत तैयार करें और सुबह बोएं।",
        "sow_rain": "{rain_day} को बारिश की संभावना है, इसलिए उसके बाद बोएं।",
        "sow_dry": "जल्द बारिश की संभावना नहीं है, इसलिए बोने से पहले खेत को हल्का पानी दें।",
        "sow_unknown": "बोने से पहले आसमान और मिट्टी की नमी देखें।",
        "no_plot": "मुझे अभी आपका खेत नहीं पता। 'मेरा खेत' खोलकर अपनी भाषा में बताएं कि आप क्या उगा रहे हैं।",
        "general": "{location} में आपकी {crop} की फसल दर्ज है। 'पानी दूं?' या 'छिड़काव करूं?' पूछें।",
        "reason_rain": "{rain_day} को बारिश की संभावना है।",
        "reason_wind": "आज तेज हवा है।",
        "reason_bad": "मौसम ठीक नहीं है।",
    },
    "kn": {
        "water_rain": "{location} ನಲ್ಲಿ ನಿಮ್ಮ {crop} ಬೆಳೆಗೆ {rain_day} ಮಳೆ ಸಾಧ್ಯತೆ ಇದೆ ({rain_mm} ಮಿಮೀ). ಇಂದು ನೀರು ಹಾಕಬೇಕಿಲ್ಲ. ಮಳೆ ಬರದಿದ್ದರೆ {dry_day} ಬೆಳಿಗ್ಗೆ ನೀರು ಹಾಕಿ.",
        "water_dry": "{location} ನಲ್ಲಿ ನಿಮ್ಮ {crop} ಬೆಳೆಗೆ ಮುಂದಿನ ಮೂರು ದಿನ ಮಳೆ ಸಾಧ್ಯತೆ ಇಲ್ಲ. ಇಂದು ಅಥವಾ ನಾಳೆ ಬೆಳಿಗ್ಗೆ ನೀರು ಹಾಕಿ.",
        "water_unknown": "{location} ನಲ್ಲಿ ನಿಮ್ಮ {crop} ಬೆಳೆಗೆ ಹವಾಮಾನ ನೋಡಲಾಗಲಿಲ್ಲ. ಮಣ್ಣು ಒಣಗಿದ್ದರೆ ಇಂದು ಬೆಳಿಗ್ಗೆ ನೀರು ಹಾಕಿ.",
        "spray_no": "{location} ನಲ್ಲಿ ನಿಮ್ಮ {crop} ಬೆಳೆಗೆ ಇಂದು ಸಿಂಪಡಣೆ ಮಾಡಬೇಡಿ. {reason} ಮುಂದಿನ ಸುರಕ್ಷಿತ ಸಮಯ ಬೆಳಿಗ್ಗೆ 6 ರಿಂದ 9 ಗಂಟೆ, ಒಣ ದಿನ.",
        "spray_yes": "{location} ನಲ್ಲಿ ನಿಮ್ಮ {crop} ಬೆಳೆಗೆ ಹವಾಮಾನ ಒಣ ಮತ್ತು ಶಾಂತವಾಗಿದೆ. ಇಂದು ಬೆಳಿಗ್ಗೆ 6 ರಿಂದ 9 ಗಂಟೆ ಸಿಂಪಡಿಸಬಹುದು.",
        "spray_unknown": "{location} ನಲ್ಲಿ ನಿಮ್ಮ {crop} ಬೆಳೆಗೆ ಹವಾಮಾನ ನೋಡಲಾಗಲಿಲ್ಲ. ಗಾಳಿ ಅಥವಾ ಮಳೆ ಇದ್ದರೆ ಸಿಂಪಡಿಸಬೇಡಿ; ಬೆಳಿಗ್ಗೆ ಮಾಡಿ.",
        "sow": "{location} ನಲ್ಲಿ ನಿಮ್ಮ {crop} ಬೆಳೆಗೆ ಬಿತ್ತನೆಯ ಸರಿಯಾದ ಸಮಯ {months}. {weather} ಹೊಲ ಸಿದ್ಧಪಡಿಸಿ ಬೆಳಿಗ್ಗೆ ಬಿತ್ತಿ.",
        "sow_rain": "{rain_day} ಮಳೆ ಸಾಧ್ಯತೆ ಇದೆ, ಆದ್ದರಿಂದ ಅದರ ನಂತರ ಬಿತ್ತಿ.",
        "sow_dry": "ಶೀಘ್ರ ಮಳೆ ಸಾಧ್ಯತೆ ಇಲ್ಲ, ಆದ್ದರಿಂದ ಬಿತ್ತನೆ ಮೊದಲು ಹೊಲಕ್ಕೆ ಸ್ವಲ್ಪ ನೀರು ಹಾಕಿ.",
        "sow_unknown": "ಬಿತ್ತನೆ ಮೊದಲು ಆಕಾಶ ಮತ್ತು ಮಣ್ಣಿನ ತೇವ ನೋಡಿ.",
        "no_plot": "ನಿಮ್ಮ ಹೊಲ ಇನ್ನೂ ನನಗೆ ಗೊತ್ತಿಲ್ಲ. 'ನನ್ನ ಹೊಲ' ತೆರೆದು ಏನು ಬೆಳೆಯುತ್ತೀರಿ ಎಂದು ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ ಹೇಳಿ.",
        "general": "{location} ನಲ್ಲಿ ನಿಮ್ಮ {crop} ಬೆಳೆ ದಾಖಲಾಗಿದೆ. 'ನೀರು ಹಾಕಬೇಕೇ?' ಅಥವಾ 'ಸಿಂಪಡಿಸಬೇಕೇ?' ಎಂದು ಕೇಳಿ.",
        "reason_rain": "{rain_day} ಮಳೆ ಸಾಧ್ಯತೆ ಇದೆ.",
        "reason_wind": "ಇಂದು ಗಾಳಿ ಜೋರಾಗಿದೆ.",
        "reason_bad": "ಹವಾಮಾನ ಸರಿಯಿಲ್ಲ.",
    },
    "ta": {
        "water_rain": "{location} இல் உங்கள் {crop} பயிருக்கு {rain_day} மழை வாய்ப்பு உள்ளது ({rain_mm} மிமீ). இன்று தண்ணீர் ஊற்ற வேண்டாம். மழை வரவில்லை என்றால் {dry_day} காலையில் தண்ணீர் ஊற்றுங்கள்.",
        "water_dry": "{location} இல் உங்கள் {crop} பயிருக்கு அடுத்த மூன்று நாட்களில் மழை வாய்ப்பு இல்லை. இன்று அல்லது நாளை காலையில் தண்ணீர் ஊற்றுங்கள்.",
        "water_unknown": "{location} இல் உங்கள் {crop} பயிருக்கு வானிலை பார்க்க முடியவில்லை. மண் உலர்ந்திருந்தால் இன்று காலையில் தண்ணீர் ஊற்றுங்கள்.",
        "spray_no": "{location} இல் உங்கள் {crop} பயிருக்கு இன்று தெளிக்க வேண்டாம். {reason} அடுத்த பாதுகாப்பான நேரம் காலை 6 முதல் 9 வரை, வறண்ட நாள்.",
        "spray_yes": "{location} இல் உங்கள் {crop} பயிருக்கு வானிலை வறண்டும் அமைதியாகவும் உள்ளது. இன்று காலை 6 முதல் 9 வரை தெளிக்கலாம்.",
        "spray_unknown": "{location} இல் உங்கள் {crop} பயிருக்கு வானிலை பார்க்க முடியவில்லை. காற்று அல்லது மழை இருந்தால் தெளிக்க வேண்டாம்; காலையில் செய்யுங்கள்.",
        "sow": "{location} இல் உங்கள் {crop} பயிருக்கு விதைப்பதற்கான சரியான நேரம் {months}. {weather} நிலத்தை தயார் செய்து காலையில் விதைக்கவும்.",
        "sow_rain": "{rain_day} மழை வாய்ப்பு உள்ளது, எனவே அதன் பிறகு விதைக்கவும்.",
        "sow_dry": "விரைவில் மழை வாய்ப்பு இல்லை, எனவே விதைப்பதற்கு முன் நிலத்திற்கு சிறிது தண்ணீர் ஊற்றுங்கள்.",
        "sow_unknown": "விதைப்பதற்கு முன் வானிலையும் மண் ஈரப்பதத்தையும் பாருங்கள்.",
        "no_plot": "உங்கள் நிலம் இன்னும் எனக்குத் தெரியவில்லை. 'என் நிலம்' திறந்து நீங்கள் என்ன பயிரிடுகிறீர்கள் என்று உங்கள் மொழியில் சொல்லுங்கள்.",
        "general": "{location} இல் உங்கள் {crop} பயிர் பதிவு செய்யப்பட்டுள்ளது. 'தண்ணீர் ஊற்றலாமா?' அல்லது 'தெளிக்கலாமா?' என்று கேளுங்கள்.",
        "reason_rain": "{rain_day} மழை வாய்ப்பு உள்ளது.",
        "reason_wind": "இன்று காற்று அதிகம்.",
        "reason_bad": "வானிலை சரியில்லை.",
    },
}

TOPIC_WORDS = {
    "water": (
        "water", "watering", "irrigate", "irrigation", "पानी", "सिंचाई", "पानी दूं",
        "ನೀರು", "ನೀರಾವರಿ", "தண்ணீர்", "பாசனம்",
    ),
    "spray": (
        "spray", "spraying", "pesticide", "fungicide", "छिड़क", "स्प्रे", "कीटनाशक",
        "ಸಿಂಪಡ", "ಸಿಂಪರಣೆ", "ಕೀಟನಾಶಕ", "தெளி", "பூச்சிக்கொல்லி",
    ),
    "sow": (
        "sow", "sowing", "cultivate", "बो", "बुवाई", "बीज", "लगा",
        "ಬಿತ್ತ", "ಬಿತ್ತನೆ", "ನಾಟಿ", "விதை", "நடவு", "பயிர்",
    ),
    "general": (
        "my farm", "my plot", "my crop", "reminder", "task", "मेरा खेत", "मेरी फसल",
        "नನ್ನ ಹೊಲ", "ನನ್ನ ಬೆಳೆ", "என் நிலம்", "என் பயிர்",
    ),
}


def _has_word(text: str, word: str) -> bool:
    if re.fullmatch(r"[a-z ]+", word):
        return bool(re.search(r"\b" + re.escape(word) + r"\b", text))
    return word in text


def detect_topic(text: str) -> str | None:
    lowered = (text or "").lower().strip()
    if not lowered:
        return None
    if any(_has_word(lowered, word) for word in TOPIC_WORDS["water"]):
        return "water"
    if any(_has_word(lowered, word) for word in TOPIC_WORDS["spray"]):
        return "spray"
    sow_hit = any(_has_word(lowered, word) for word in TOPIC_WORDS["sow"])
    if not sow_hit:
        sow_hit = bool(
            re.search(
                r"\b(when|should|can|shall|time|best)\b.*\b(plant|sow|sowing|planting)\b",
                lowered,
            )
        )
    if sow_hit:
        return "sow"
    if any(_has_word(lowered, word) for word in TOPIC_WORDS["general"]):
        return "general"
    return None


def _crop_name(key: str, lang: str) -> str:
    return crop_display_name(key, lang)


def _fmt_date(value: str | None, lang: str) -> str:
    parsed = parse_date(value or "")
    if parsed is None:
        return value or ""
    names = MONTH_NAMES.get(lang, MONTH_NAMES["en"])
    return f"{parsed.day} {names[parsed.month - 1]}"


def _pick_plot(plots: list[dict[str, Any]], question: str) -> dict[str, Any] | None:
    if not plots:
        return None
    crop = match_crop(question)
    if crop:
        for plot in plots:
            if plot.get("crop_key") == crop.key:
                return plot
    return plots[0]


def _rainy_days(weather: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        day for day in (weather.get("daily") or [])
        if (day.get("precipitation_mm") or 0) >= 2.0
        or (day.get("precip_prob_pct") or 0) >= 50
    ]


def _next_dry_day(weather: dict[str, Any], after: date) -> date:
    rainy = {str(day.get("date")) for day in _rainy_days(weather)}
    for offset in range(1, 6):
        candidate = after + timedelta(days=offset)
        if candidate.isoformat() not in rainy:
            return candidate
    return after + timedelta(days=1)


def _weather_source(weather: dict[str, Any], location: str) -> dict[str, Any]:
    return weather.get("source") or {
        "initial": "O",
        "title": f"Open-Meteo — {location} forecast",
        "domain": "open-meteo.com",
        "url": "https://open-meteo.com/",
        "tagKey": "sourceWeather",
    }


def _response(
    text: str,
    lang: str,
    topic: str,
    crop_key: str,
    location: str,
    *,
    source: dict[str, Any] | None = None,
    fetch_ms: int = 0,
    stt_ms: int | None = None,
) -> dict[str, Any]:
    timings: list[list[Any]] = []
    if stt_ms:
        timings.append(["tStt", stt_ms])
    if fetch_ms:
        timings.append(["tFetch", fetch_ms])
    timings.append(["tGenerate", 8])
    return {
        "text": text,
        "sources": [source] if source else [],
        "tools": ["farm_reminders"] + (["weather_api"] if fetch_ms else []),
        "confidence": 0.92,
        "is_fallback": False,
        "timings_ms": timings,
        "farm": {"crop": crop_key, "location": location, "topic": topic},
    }


def plot_context(farmer_id: str, lang: str = "en") -> str:
    """Small factual summary of the saved plot, for general crop questions."""
    if not farmer_id:
        return ""
    plot = storage.get_farm(farmer_id)
    if not plot:
        return ""
    crop_key = plot.get("crop_key") or plot.get("crop") or ""
    crop_name = _crop_name(crop_key, lang) if crop_key else ""
    bits: list[str] = []
    if crop_name:
        bits.append(f"crop: {crop_name}")
    area = plot.get("area_acres")
    if area:
        try:
            bits.append(f"area: {float(area):g} acres")
        except (TypeError, ValueError):
            pass
    if plot.get("location"):
        bits.append(f"village/town: {plot['location']}")
    if plot.get("stage"):
        bits.append(f"stage: {plot['stage']}")
    if plot.get("sowing_date"):
        bits.append(f"sowing date: {plot['sowing_date']}")
    if not bits:
        return ""
    return "The farmer's registered plot — " + "; ".join(bits) + "."


def enrich_with_plot(question: str, farmer_id: str, lang: str = "en") -> str:
    context = plot_context(farmer_id, lang)
    if not context:
        return question
    return context + "\n\nFarmer's question: " + question


async def answer_farm_question(
    question: str,
    lang: str = "en",
    farmer_id: str = "",
    stt_ms: int | None = None,
) -> dict[str, Any] | None:
    """Answer watering/spraying/sowing questions from the saved plot + weather."""
    topic = detect_topic(question)
    if topic is None:
        return None

    lang = lang if lang in TEXT else "en"
    strings = TEXT[lang]
    plots = [storage.get_farm(farmer_id)] if farmer_id else []
    plots = [plot for plot in plots if plot]
    plot = _pick_plot(plots, question)

    if plot is None:
        # Never hijack general crop questions when no plot is registered.
        if topic == "general" and farmer_id:
            return _response(strings["no_plot"], lang, topic, "", "")
        return None

    crop_key = plot.get("crop_key") or plot.get("crop") or ""
    crop_name = _crop_name(crop_key, lang)
    location = plot.get("location") or "Kolar"
    crop_info = crop_by_key(crop_key)

    started = time.perf_counter()
    weather = await get_weather_forecast(location)
    fetch_ms = int((time.perf_counter() - started) * 1000)
    weather_ok = not weather.get("error")
    rainy = _rainy_days(weather) if weather_ok else []
    source = _weather_source(weather, location) if weather_ok else None

    if topic == "water":
        if not weather_ok:
            text = strings["water_unknown"].format(crop=crop_name, location=location)
        elif rainy:
            rain_day = str(rainy[0].get("date"))
            rain_mm = int(round(float(rainy[0].get("precipitation_mm") or 0)))
            dry = _next_dry_day(weather, parse_date(rain_day) or date.today())
            text = strings["water_rain"].format(
                crop=crop_name,
                location=location,
                rain_day=_fmt_date(rain_day, lang),
                rain_mm=rain_mm,
                dry_day=_fmt_date(dry.isoformat(), lang),
            )
        else:
            text = strings["water_dry"].format(crop=crop_name, location=location)

    elif topic == "spray":
        if not weather_ok:
            text = strings["spray_unknown"].format(crop=crop_name, location=location)
        else:
            today_weather = (weather.get("daily") or [{}])[0]
            windy = (today_weather.get("wind_max_kmh") or 0) >= 18.0
            if rainy or windy:
                if rainy:
                    reason = strings["reason_rain"].format(
                        rain_day=_fmt_date(str(rainy[0].get("date")), lang)
                    )
                elif windy:
                    reason = strings["reason_wind"]
                else:
                    reason = strings["reason_bad"]
                text = strings["spray_no"].format(
                    crop=crop_name, location=location, reason=reason
                )
            else:
                text = strings["spray_yes"].format(crop=crop_name, location=location)

    elif topic == "sow":
        months = month_range(crop_info.sowing_months, lang) if crop_info else ""
        if not weather_ok:
            weather_note = strings["sow_unknown"]
        elif rainy:
            weather_note = strings["sow_rain"].format(
                rain_day=_fmt_date(str(rainy[0].get("date")), lang)
            )
        else:
            weather_note = strings["sow_dry"]
        text = strings["sow"].format(
            crop=crop_name, location=location, months=months, weather=weather_note
        )

    else:
        text = strings["general"].format(crop=crop_name, location=location)

    return _response(
        text,
        lang,
        topic,
        crop_key,
        location,
        source=source,
        fetch_ms=fetch_ms,
        stt_ms=stt_ms,
    )
