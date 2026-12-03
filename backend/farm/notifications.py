"""Localized, deduplicated farm notifications with a backend scheduler.

In-app delivery is always stored in SQLite. Notification voice playback is
handled by the existing /api/tts endpoint from the frontend.
"""

from __future__ import annotations

import asyncio
import json
import os
from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from backend.farm import catalog, db, intelligence
from backend.farm.service import FarmService, new_notification_id, now_iso

IST = timezone(timedelta(hours=5, minutes=30))
CATEGORIES = {
    "stage_reminder", "weather_alert", "rain_precaution", "spray_precaution", "irrigation",
    "inspection", "soil_testing", "fertilizer_management", "pest_disease_monitoring",
    "harvest_preparation", "farmer_reported_problem", "advisory",
}

TEMPLATES: dict[str, dict[str, dict[str, str]]] = {
    "stage_reminder": {
        "en": {"title": "Stage check: {crop}",
               "message": "Your {crop} in {field} is recorded at {stage}, {days} days after sowing. Confirm the current stage so advice stays accurate.",
               "action": "Confirm current stage"},
        "hi": {"title": "फसल चरण जाँच: {crop}",
               "message": "{field} में आपकी {crop} फसल {stage} चरण पर दर्ज है, बुवाई के {days} दिन बाद। सही सलाह के लिए वर्तमान चरण की पुष्टि करें।",
               "action": "वर्तमान चरण की पुष्टि करें"},
        "kn": {"title": "ಬೆಳೆ ಹಂತ ಪರಿಶೀಲನೆ: {crop}",
               "message": "{field} ನಿಮ್ಮ {crop} ಬೆಳೆ {stage} ಹಂತದಲ್ಲಿ ದಾಖಲಾಗಿದೆ, ಬಿತ್ತನೆಯ {days} ದಿನಗಳ ನಂತರ. ಸರಿಯಾದ ಸಲಹೆಗಾಗಿ ಪ್ರಸ್ತುತ ಹಂತವನ್ನು ದೃಢೀಕರಿಸಿ.",
               "action": "ಪ್ರಸ್ತುತ ಹಂತ ದೃಢೀಕರಿಸಿ"},
        "ta": {"title": "பயிர் நிலை சரிபார்ப்பு: {crop}",
               "message": "{field} உங்கள் {crop} பயிர் {stage} நிலையில் பதிவாகியுள்ளது, விதைத்த {days} நாட்களுக்குப் பிறகு. சரியான ஆலோசனைக்கு தற்போதைய நிலையை உறுதிப்படுத்துங்கள்.",
               "action": "தற்போதைய நிலையை உறுதிப்படுத்து"},
    },
    "rain_precaution": {
        "en": {"title": "Rain precaution for {crop}",
               "message": "Rain is likely near {location}. Delay irrigation and spraying in {field} and check drainage.",
               "action": "Check drainage and delay irrigation"},
        "hi": {"title": "{crop} के लिए बारिश की सावधानी",
               "message": "{location} के पास बारिश की संभावना है। {field} में सिंचाई और छिड़काव टालें और जल निकासी जाँचें।",
               "action": "जल निकासी जाँचें और सिंचाई टालें"},
        "kn": {"title": "{crop}ಗೆ ಮಳೆ ಮುನ್ನೆಚ್ಚರಿಕೆ",
               "message": "{location} ಬಳಿ ಮಳೆ ಸಾಧ್ಯತೆ ಇದೆ. {field} ನಲ್ಲಿ ನೀರಾವರಿ ಮತ್ತು ಸಿಂಪಡಣೆ ಮುಂದೂಡಿ, ನೀರು ಹರಿವನ್ನು ಪರಿಶೀಲಿಸಿ.",
               "action": "ನೀರು ಹರಿವು ಪರಿಶೀಲಿಸಿ, ನೀರಾವರಿ ಮುಂದೂಡಿ"},
        "ta": {"title": "{crop}க்கு மழை முன்னெச்சரிக்கை",
               "message": "{location} அருகே மழை வாய்ப்பு. {field}ல் நீர்ப்பாசனம், தெளிப்பை தள்ளிப் போட்டு வடிகால் வசதியை சரிபார்க்கவும்.",
               "action": "வடிகாலை சரிபார்த்து நீர்ப்பாசனத்தை தள்ளிப் போடு"},
    },
    "spray_precaution": {
        "en": {"title": "Avoid spraying in high wind",
               "message": "Wind is strong near {location}. Do not spray in {field}; wait for a calm, dry morning.",
               "action": "Wait for calm weather"},
        "hi": {"title": "तेज़ हवा में छिड़काव न करें",
               "message": "{location} के पास तेज़ हवा है। {field} में छिड़काव न करें; शांत, सूखी सुबह का इंतज़ार करें।",
               "action": "शांत मौसम का इंतज़ार करें"},
        "kn": {"title": "ಬಲವಾದ ಗಾಳಿಯಲ್ಲಿ ಸಿಂಪಡಣೆ ಬೇಡ",
               "message": "{location} ಬಳಿ ಬಲವಾದ ಗಾಳಿ ಇದೆ. {field} ನಲ್ಲಿ ಸಿಂಪಡಣೆ ಮಾಡಬೇಡಿ; ಶಾಂತ, ಒಣ ಬೆಳಿಗ್ಗೆಗಾಗಿ ಕಾಯಿರಿ.",
               "action": "ಶಾಂತ ಹವಾಮಾನಕ್ಕಾಗಿ ಕಾಯಿರಿ"},
        "ta": {"title": "பலத்த காற்றில் தெளிக்க வேண்டாம்",
               "message": "{location} அருகே பலத்த காற்று. {field}ல் தெளிக்க வேண்டாம்; அமைதியான, வறண்ட காலைக்காக காத்திருங்கள்.",
               "action": "அமைதியான வானிலைக்காக காத்திருங்கள்"},
    },
    "irrigation": {
        "en": {"title": "Irrigation check for {crop}",
               "message": "Weather is warm and dry near {location}. Check soil moisture in {field} before irrigating {crop}.",
               "action": "Check soil moisture, then irrigate if dry"},
        "hi": {"title": "{crop} के लिए सिंचाई जाँच",
               "message": "{location} के पास गर्म और सूखा मौसम है। {crop} को सींचने से पहले {field} में मिट्टी की नमी जाँचें।",
               "action": "मिट्टी की नमी जाँचें, सूखी हो तभी सिंचाई करें"},
        "kn": {"title": "{crop}ಗೆ ನೀರಾವರಿ ಪರಿಶೀಲನೆ",
               "message": "{location} ಬಳಿ ಬಿಸಿ, ಒಣ ಹವೆ ಇದೆ. {crop}ಗೆ ನೀರು ಹಾಕುವ ಮೊದಲು {field} ನಲ್ಲಿ ಮಣ್ಣಿನ ತೇವಾಂಶ ಪರಿಶೀಲಿಸಿ.",
               "action": "ಮಣ್ಣಿನ ತೇವಾಂಶ ನೋಡಿ, ಒಣಗಿದ್ದರೆ ಮಾತ್ರ ನೀರು ಹಾಕಿ"},
        "ta": {"title": "{crop}க்கு நீர்ப்பாசன சரிபார்ப்பு",
               "message": "{location} அருகே வெப்பமான, வறண்ட வானிலை. {crop}க்கு நீர் விடும் முன் {field}ல் மண் ஈரப்பதத்தை பாருங்கள்.",
               "action": "மண் ஈரப்பதம் பார்த்து, உலர்ந்தால் மட்டும் நீர் விடுங்கள்"},
    },
    "inspection": {
        "en": {"title": "Field inspection for {crop}",
               "message": "Inspect {crop} in {field}: check plant stand, leaf colour, pests and soil moisture.",
               "action": "Walk the field and record findings"},
        "hi": {"title": "{crop} के लिए खेत निरीक्षण",
               "message": "{field} में {crop} का निरीक्षण करें: पौधों की संख्या, पत्तियों का रंग, कीट और मिट्टी की नमी जाँचें।",
               "action": "खेत का निरीक्षण करें और नतीजे दर्ज करें"},
        "kn": {"title": "{crop}ಗೆ ಹೊಲ ಪರಿಶೀಲನೆ",
               "message": "{field} ನಲ್ಲಿ {crop} ಪರಿಶೀಲಿಸಿ: ಸಸ್ಯ ಸಂಖ್ಯೆ, ಎಲೆ ಬಣ್ಣ, ಕೀಟಗಳು ಮತ್ತು ಮಣ್ಣಿನ ತೇವಾಂಶ ನೋಡಿ.",
               "action": "ಹೊಲ ಪರಿಶೀಲಿಸಿ, ವೀಕ್ಷಣೆ ದಾಖಲಿಸಿ"},
        "ta": {"title": "{crop}க்கு நில சரிபார்ப்பு",
               "message": "{field}ல் {crop} பயிரை பாருங்கள்: செடிகளின் எண்ணிக்கை, இலை நிறம், பூச்சிகள், மண் ஈரப்பதம்.",
               "action": "நிலத்தை சரிபார்த்து கண்டறிவதை பதிவு செய்"},
    },
    "soil_testing": {
        "en": {"title": "Soil test reminder for {field}",
               "message": "No recent verified lab soil test is on record for {field}. Collect a sample for pH, organic carbon and N-P-K at a KVK or soil testing lab.",
               "action": "Plan a verified soil test"},
        "hi": {"title": "{field} के लिए मिट्टी जाँच",
               "message": "{field} के लिए हाल का सत्यापित प्रयोगशाला मिट्टी परीक्षण मौजूद नहीं है। KVK या मिट्टी परीक्षण प्रयोगशाला में pH, जैविक कार्बन और N-P-K के लिए नमूना दें।",
               "action": "सत्यापित मिट्टी परीक्षण की योजना बनाएँ"},
        "kn": {"title": "{field}ಗೆ ಮಣ್ಣು ಪರೀಕ್ಷೆ ನೆನಪು",
               "message": "{field} ನಲ್ಲಿ ಇತ್ತೀಚಿನ ಪರಿಶೀಲಿತ ಪ್ರಯೋಗಾಲಯ ಮಣ್ಣು ಪರೀಕ್ಷೆ ದಾಖಲೆಯಿಲ್ಲ. pH, ಸಾವಯವ ಇಂಗಾಲ ಮತ್ತು N-P-K ಗಾಗಿ KVK ಅಥವಾ ಮಣ್ಣು ಪರೀಕ್ಷಾ ಪ್ರಯೋಗಾಲಯಕ್ಕೆ ಮಾದರಿ ನೀಡಿ.",
               "action": "ಪರಿಶೀಲಿತ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಯೋಜಿಸಿ"},
        "ta": {"title": "{field}க்கு மண் பரிசோதனை நினைவூட்டல்",
               "message": "{field}க்கு சமீபத்திய சான்றளிக்கப்பட்ட ஆய்வக மண் பரிசோதனை இல்லை. pH, கரிம கார்பன், N-P-K க்கு KVK அல்லது மண் பரிசோதனை ஆய்வகத்தில் மாதிரி கொடுங்கள்.",
               "action": "சான்றளிக்கப்பட்ட மண் பரிசோதனையை திட்டமிடு"},
    },
    "pest_disease_monitoring": {
        "en": {"title": "Inspect {crop} for pests or disease",
               "message": "Monitor {crop} in {field} at the {stage} stage. Photograph unusual symptoms and contact KVK before any spray.",
               "action": "Inspect and photograph symptoms"},
        "hi": {"title": "{crop} में कीट या रोग जाँच",
               "message": "{field} में {stage} चरण पर {crop} की निगरानी करें। असामान्य लक्षणों की फोटो लें और छिड़काव से पहले KVK से संपर्क करें।",
               "action": "निरीक्षण करें और लक्षणों की फोटो लें"},
        "kn": {"title": "{crop} ನಲ್ಲಿ ಕೀಟ ಅಥವಾ ರೋಗ ಪರಿಶೀಲನೆ",
               "message": "{field} ನಲ್ಲಿ {stage} ಹಂತದಲ್ಲಿ {crop} ಗಮನಿಸಿ. ಅಸಾಮಾನ್ಯ ಲಕ್ಷಣಗಳ ಫೋಟೋ ತೆಗೆದು ಸಿಂಪಡಣೆ ಮೊದಲು KVK ಸಂಪರ್ಕಿಸಿ.",
               "action": "ಪರಿಶೀಲಿಸಿ, ಲಕ್ಷಣಗಳ ಫೋಟೋ ತೆಗೆಯಿರಿ"},
        "ta": {"title": "{crop}ல் பூச்சி அல்லது நோய் சரிபார்ப்பு",
               "message": "{field}ல் {stage} நிலையில் {crop} கண்காணியுங்கள். அசாதாரண அறிகுறிகளை படம் எடுத்து, தெளிப்புக்கு முன் KVK தொடர்பு கொள்ளுங்கள்.",
               "action": "பரிசோதித்து அறிகுறிகளை படம் எடு"},
    },
    "harvest_preparation": {
        "en": {"title": "Harvest preparation for {crop}",
               "message": "The expected harvest window for {crop} in {field} is near. Check maturity in the field and arrange labour, crates and transport.",
               "action": "Check maturity and prepare harvest"},
        "hi": {"title": "{crop} के लिए कटाई की तैयारी",
               "message": "{field} में {crop} की अनुमानित कटाई का समय नज़दीक है। खेत में पकाई जाँचें और मज़दूर, क्रेट और परिवहन की व्यवस्था करें।",
               "action": "पकाई जाँचें और कटाई की तैयारी करें"},
        "kn": {"title": "{crop}ಗೆ ಕೊಯ್ಲು ಸಿದ್ಧತೆ",
               "message": "{field} ನಲ್ಲಿ {crop} ನಿರೀಕ್ಷಿತ ಕೊಯ್ಲು ಸಮಯ ಸಮೀಪಿಸಿದೆ. ಹೊಲದಲ್ಲಿ ಪಕ್ವತೆ ಪರಿಶೀಲಿಸಿ, ಕೂಲಿ, ಪೆಟ್ಟಿಗೆ ಮತ್ತು ಸಾಗಣೆ ವ್ಯವಸ್ಥೆ ಮಾಡಿ.",
               "action": "ಪಕ್ವತೆ ಪರಿಶೀಲಿಸಿ, ಕೊಯ್ಲು ಸಿದ್ಧತೆ ಮಾಡಿ"},
        "ta": {"title": "{crop}க்கு அறுவடை தயாரிப்பு",
               "message": "{field}ல் {crop} எதிர்பார்க்கப்பட்ட அறுவடை காலம் நெருங்குகிறது. நிலத்தில் முதிர்ச்சியை பார்த்து, கூலி, பெட்டி, போக்குவரத்தை ஏற்பாடு செய்யுங்கள்.",
               "action": "முதிர்ச்சியை பார்த்து அறுவடைக்கு தயாராகு"},
    },
    "farmer_reported_problem": {
        "en": {"title": "Problem recorded for {crop}",
               "message": "Your report for {crop} in {field} has been saved. Inspect the affected plants and contact KVK before any chemical use.",
               "action": "Inspect and contact KVK"},
        "hi": {"title": "{crop} की समस्या दर्ज",
               "message": "{field} में {crop} की आपकी शिकायत दर्ज हो गई है। प्रभावित पौधों की जाँच करें और किसी भी रसायन से पहले KVK से संपर्क करें।",
               "action": "जाँच करें और KVK से संपर्क करें"},
        "kn": {"title": "{crop} ಸಮಸ್ಯೆ ದಾಖಲಾಗಿದೆ",
               "message": "{field} ನಲ್ಲಿ {crop} ನಿಮ್ಮ ದೂರು ದಾಖಲಾಗಿದೆ. ಬಾಧಿತ ಸಸ್ಯಗಳನ್ನು ಪರಿಶೀಲಿಸಿ, ಯಾವುದೇ ರಾಸಾಯನಿಕ ಮೊದಲು KVK ಸಂಪರ್ಕಿಸಿ.",
               "action": "ಪರಿಶೀಲಿಸಿ, KVK ಸಂಪರ್ಕಿಸಿ"},
        "ta": {"title": "{crop} பிரச்சினை பதிவாகியது",
               "message": "{field}ல் {crop} பற்றிய உங்கள் புகார் பதிவாகிவிட்டது. பாதிக்கப்பட்ட செடிகளை பார்த்து, எந்த ரசாயனத்திற்கும் முன் KVK தொடர்பு கொள்ளுங்கள்.",
               "action": "பரிசோதித்து KVK தொடர்பு கொள்"},
    },
    "advisory": {
        "en": {"title": "Farm advisory for {crop}",
               "message": "{message}",
               "action": "Review the advisory"},
        "hi": {"title": "{crop} के लिए कृषि सलाह", "message": "{message}", "action": "सलाह देखें"},
        "kn": {"title": "{crop}ಗೆ ಕೃಷಿ ಸಲಹೆ", "message": "{message}", "action": "ಸಲಹೆ ನೋಡಿ"},
        "ta": {"title": "{crop}க்கு வேளாண் ஆலோசனை", "message": "{message}", "action": "ஆலோசனையை பார்"},
    },
}


STAGE_LABELS: dict[str, dict[str, str]] = {
    "land_preparation": {"en": "Land preparation", "hi": "खेत की तैयारी", "kn": "ಭೂಮಿ ಸಿದ್ಧತೆ", "ta": "நிலம் தயாரிப்பு"},
    "sowing": {"en": "Sowing", "hi": "बुवाई", "kn": "ಬಿತ್ತನೆ", "ta": "விதைப்பு"},
    "germination": {"en": "Germination", "hi": "अंकुरण", "kn": "ಮೊಳಕೆಯೊಡೆಯುವಿಕೆ", "ta": "முளைப்பு"},
    "seedling_establishment": {"en": "Seedling establishment", "hi": "रोपाई / पौध स्थापना", "kn": "ಸಸಿ ಬೇರೂರುವಿಕೆ", "ta": "நாற்று நிலை"},
    "vegetative_growth": {"en": "Vegetative growth", "hi": "वानस्पतिक वृद्धि", "kn": "ಸಸ್ಯ ಬೆಳವಣಿಗೆ", "ta": "தாவர வளர்ச்சி"},
    "flowering": {"en": "Flowering", "hi": "फूल आना", "kn": "ಹೂಬಿಡುವ ಹಂತ", "ta": "பூக்கும் நிலை"},
    "fruiting": {"en": "Fruiting", "hi": "फल बनना", "kn": "ಕಾಯಿ / ಹಣ್ಣು ಹಂತ", "ta": "காய்க்கும் நிலை"},
    "maturity": {"en": "Maturity", "hi": "पकना", "kn": "ಪಕ್ವತೆ", "ta": "முதிர்ச்சி"},
    "harvesting": {"en": "Harvesting", "hi": "कटाई", "kn": "ಕೊಯ್ಲು", "ta": "அறுவடை"},
    "post_harvest": {"en": "Post-harvest", "hi": "कटाई के बाद", "kn": "ಕೊಯ್ಲು ನಂತರ", "ta": "அறுவடைக்குப் பின்"},
}

CROP_LABELS: dict[str, dict[str, str]] = {
    "tomato": {"en": "Tomato", "hi": "टमाटर", "kn": "ಟೊಮೆಟೊ", "ta": "தக்காளி"},
    "ragi": {"en": "Ragi", "hi": "रागी", "kn": "ರಾಗಿ", "ta": "கேழ்வரகு"},
    "onion": {"en": "Onion", "hi": "प्याज", "kn": "ಈರುಳ್ಳಿ", "ta": "வெங்காயம்"},
    "paddy": {"en": "Paddy", "hi": "धान", "kn": "ಭತ್ತ", "ta": "நெல்"},
    "rice": {"en": "Rice", "hi": "धान", "kn": "ಭತ್ತ", "ta": "நெல்"},
    "maize": {"en": "Maize", "hi": "मक्का", "kn": "ಮೆಕ್ಕೆಜೋಳ", "ta": "மக்காச்சೋள"},
    "potato": {"en": "Potato", "hi": "आलू", "kn": "ಆಲೂಗಡ್ಡೆ", "ta": "உருளைக்கிழங்கு"},
    "chilli": {"en": "Chilli", "hi": "मिर्च", "kn": "ಮೆಣಸಿನಕಾಯಿ", "ta": "மிளகாய்"},
}


def _loc_stage(stage: str | None, crop_key: str | None, lang: str) -> str:
    key = (stage or "sowing").lower()
    if key in STAGE_LABELS:
        return STAGE_LABELS[key].get(lang, STAGE_LABELS[key]["en"])
    return catalog.stage_label(stage, crop_key)


def _loc_crop(crop_name: str, crop_key: str | None, lang: str) -> str:
    key = (crop_key or crop_name or "").lower().strip()
    if key in CROP_LABELS:
        return CROP_LABELS[key].get(lang, crop_name)
    return crop_name


def _text(category: str, lang: str, values: dict[str, Any]) -> dict[str, str]:
    lang = lang if lang in {"en", "hi", "kn", "ta"} else "en"
    template = TEMPLATES.get(category, TEMPLATES["advisory"]).get(lang) or TEMPLATES["advisory"]["en"]
    safe = {k: ("" if v is None else v) for k, v in values.items()}
    return {key: str(value).format(**safe) for key, value in template.items()}


def _now_ist() -> datetime:
    return datetime.now(IST)


def _quiet_window(prefs: dict[str, Any] | None) -> tuple[time, time]:
    start = time(21, 0)
    end = time(6, 0)
    if prefs:
        try:
            start = time.fromisoformat(prefs.get("quiet_start") or "21:00")
            end = time.fromisoformat(prefs.get("quiet_end") or "06:00")
        except ValueError:
            pass
    return start, end


def _delivery_time(prefs: dict[str, Any] | None) -> tuple[str, str]:
    current = _now_ist()
    start, end = _quiet_window(prefs)
    in_quiet = (start <= current.time() < end) if start > end else (current.time() >= start or current.time() < end)
    if not in_quiet:
        return current.isoformat(timespec="seconds"), "pending"
    wake = datetime.combine(current.date(), end, tzinfo=IST)
    if start > end and current.time() >= start:
        wake += timedelta(days=1)
    return wake.isoformat(timespec="seconds"), "scheduled"


def get_prefs(service: FarmService, farmer_id: int) -> dict[str, Any]:
    with service._conn() as conn:
        prefs = db.one(conn, "SELECT * FROM notification_prefs WHERE farmer_id = ?", (farmer_id,))
    if not prefs:
        prefs = {"farmer_id": farmer_id, "quiet_start": "21:00", "quiet_end": "06:00",
                 "enabled_categories": "", "updated_at": None}
    prefs["enabled_categories"] = [c for c in (prefs.get("enabled_categories") or "").split(",") if c]
    return prefs


def save_prefs(service: FarmService, farmer_id: int, quiet_start: str, quiet_end: str,
               enabled_categories: list[str]) -> dict[str, Any]:
    try:
        time.fromisoformat(quiet_start)
        time.fromisoformat(quiet_end)
    except ValueError:
        raise ValueError("Quiet hours must be HH:MM.")
    bad = [c for c in enabled_categories if c not in CATEGORIES]
    if bad:
        raise ValueError(f"Unknown notification categories: {', '.join(bad)}")
    with service._conn() as conn:
        conn.execute(
            "INSERT INTO notification_prefs (farmer_id, quiet_start, quiet_end, enabled_categories, updated_at)"
            " VALUES (?, ?, ?, ?, ?) ON CONFLICT(farmer_id) DO UPDATE SET quiet_start = excluded.quiet_start,"
            " quiet_end = excluded.quiet_end, enabled_categories = excluded.enabled_categories,"
            " updated_at = excluded.updated_at",
            (farmer_id, quiet_start, quiet_end, ",".join(enabled_categories), now_iso()),
        )
    return get_prefs(service, farmer_id)


def create_notification(service: FarmService, farmer_id: int, field_id: int | None, crop_id: int | None,
                        language: str, category: str, priority: str, values: dict[str, Any],
                        recommended_action: str | None = None, source_urls: list[str] | None = None,
                        confidence: float | None = None, dedupe_key: str | None = None) -> dict[str, Any] | None:
    if category not in CATEGORIES:
        category = "advisory"
    prefs = get_prefs(service, farmer_id)
    if prefs["enabled_categories"] and category not in prefs["enabled_categories"]:
        return None
    lang = language if language in {"en", "hi", "kn", "ta"} else "en"
    localized = _text(category, lang, values)
    action_text = localized["action"] if category in TEMPLATES and category != "advisory" else (recommended_action or localized["action"])
    if dedupe_key:
        with service._conn() as conn:
            existing = db.one(conn, "SELECT * FROM notifications WHERE dedupe_key = ?", (dedupe_key,))
            if existing:
                if existing.get("language") != lang:
                    conn.execute(
                        "UPDATE notifications SET title = ?, message = ?, recommended_action = ?, language = ? WHERE id = ?",
                        (localized["title"], localized["message"], action_text, lang, existing["id"]),
                    )
                    existing = db.one(conn, "SELECT * FROM notifications WHERE id = ?", (existing["id"],)) or existing
                existing["source_urls"] = json.loads(existing["source_urls"] or "[]")
                return existing
    scheduled_at, status = _delivery_time(prefs)
    notification_id = new_notification_id()
    with service._conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO notifications (notification_id, farmer_id, field_id, crop_id, title, message,"
            " language, category, priority, recommended_action, source_urls, confidence, created_at,"
            " scheduled_at, status, dedupe_key)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (notification_id, farmer_id, field_id, crop_id, localized["title"], localized["message"],
             lang, category, priority,
             action_text, json.dumps(source_urls or []), confidence,
             now_iso(), scheduled_at, status, dedupe_key),
        )
        row = db.one(conn, "SELECT * FROM notifications WHERE dedupe_key = ? OR notification_id = ?",
                     (dedupe_key, notification_id))
    if row:
        row["source_urls"] = json.loads(row["source_urls"] or "[]")
    return row


async def ensure_for_cycle(service: FarmService, cycle: dict[str, Any]) -> list[dict[str, Any]]:
    fields = service.list_fields(cycle["farmer_id"])
    field = next((f for f in fields if f["id"] == cycle["field_id"]), None)
    if not field:
        return []
    weather = await intelligence.field_weather(service, field)
    soil_records = service.list_soil_records(cycle["field_id"])
    created: list[dict[str, Any]] = []
    lang = cycle.get("farmer_language") or "en"
    today_key = date.today().isoformat()

    stage_values = {
        "crop": _loc_crop(cycle["crop_name"], cycle.get("crop_key"), lang),
        "field": cycle.get("field_name") or field.get("name") or "field",
        "stage": _loc_stage(cycle.get("stage"), cycle.get("crop_key"), lang),
        "days": intelligence.days_after_sowing(cycle),
    }
    stage_note = create_notification(
        service, cycle["farmer_id"], cycle["field_id"], cycle["id"], lang, "stage_reminder", "normal",
        stage_values, source_urls=["https://www.icar.org.in/"], confidence=0.9,
        dedupe_key=f"stage:{cycle['id']}:{cycle.get('stage')}",
    )
    if stage_note:
        created.append(stage_note)

    recs = intelligence.recommendations_for_cycle(cycle, weather, soil_records)
    for rec in recs:
        category = rec["category"]
        if category == "rain_precaution" and "wind" in rec["title"].lower():
            category = "spray_precaution"
        values = {
            "crop": _loc_crop(cycle["crop_name"], cycle.get("crop_key"), lang),
            "field": cycle.get("field_name") or field.get("name") or "field",
            "stage": _loc_stage(cycle.get("stage"), cycle.get("crop_key"), lang),
            "location": (weather.get("location") if weather and not weather.get("error") else None)
                        or cycle.get("farm_location") or "your farm",
            "message": rec["reason"],
        }
        key = f"cyc:{cycle['id']}:{category}:{rec['title'][:24]}:{today_key}"
        note = create_notification(
            service, cycle["farmer_id"], cycle["field_id"], cycle["id"], lang,
            category, "high" if category in {"rain_precaution", "spray_precaution", "weather_alert"} else "normal",
            values, recommended_action=rec["action"], source_urls=rec["source_urls"],
            confidence=rec["confidence"], dedupe_key=key,
        )
        if note:
            created.append(note)
    return created


async def generate_all(service: FarmService) -> list[dict[str, Any]]:
    created: list[dict[str, Any]] = []
    for farmer in service.list_farmers():
        for cycle in service.list_cycles(farmer["id"]):
            try:
                created.extend(await ensure_for_cycle(service, cycle))
            except Exception:
                continue
    return created


def notify_observation(service: FarmService, cycle: dict[str, Any], kind: str,
                       observation_id: int, source_urls: list[str], confidence: float) -> dict[str, Any] | None:
    lang = cycle.get("farmer_language") or "en"
    values = {
        "crop": cycle["crop_name"],
        "field": cycle.get("field_name") or "field",
        "stage": catalog.stage_label(cycle.get("stage"), cycle.get("crop_key")),
        "location": cycle.get("farm_location") or "your farm",
        "message": kind,
    }
    category = "farmer_reported_problem" if kind in {"pest", "disease", "damage", "yellow_leaves", "leaf_discoloration"} else "advisory"
    return create_notification(
        service, cycle["farmer_id"], cycle["field_id"], cycle["id"], lang, category,
        "high" if category == "farmer_reported_problem" else "normal", values,
        source_urls=source_urls, confidence=confidence,
        dedupe_key=f"obs:{observation_id}",
    )


def task_from_advice(service: FarmService, cycle: dict[str, Any], lang: str,
                     item: dict[str, Any]) -> dict[str, Any] | None:
    """Persist one Gemini actionable recommendation as a farmer task notification."""
    when = str(item.get("when") or "").strip()
    values = {
        "crop": _loc_crop(cycle["crop_name"], cycle.get("crop_key"), lang),
        "field": cycle.get("field_name") or "field",
        "stage": _loc_stage(cycle.get("stage"), cycle.get("crop_key"), lang),
        "location": cycle.get("farm_location") or "your farm",
        "message": " ".join(str(x or "") for x in (item.get("what"), item.get("why"))).strip(),
    }
    key = f"ai_task:{cycle['id']}:{date.today().isoformat()}:{when[:24]}"
    return create_notification(
        service, cycle["farmer_id"], cycle["field_id"], cycle["id"], lang, "advisory",
        "high" if "avoid" in when.lower() else "normal",
        values, recommended_action=item.get("how") or item.get("when") or item.get("action"),
        source_urls=item.get("source_urls") or [], confidence=item.get("confidence") or 0.6,
        dedupe_key=key,
    )


async def tasks_for_advice(service: FarmService, cycle: dict[str, Any], lang: str,
                           advice_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    created: list[dict[str, Any]] = []
    for item in advice_items or []:
        note = task_from_advice(service, cycle, lang, item)
        if note:
            created.append(note)
    return created


def list_notifications(service: FarmService, farmer_id: int, include_dismissed: bool = False) -> list[dict[str, Any]]:
    sql = "SELECT * FROM notifications WHERE farmer_id = ?"
    if not include_dismissed:
        sql += " AND dismissed_at IS NULL"
    sql += " ORDER BY created_at DESC, id DESC LIMIT 100"
    with service._conn() as conn:
        result = db.rows(conn, sql, (farmer_id,))
    for row in result:
        row["source_urls"] = json.loads(row["source_urls"] or "[]")
    return result


def update_notification(service: FarmService, farmer_id: int, notification_id: str,
                        action: str, minutes: int = 60) -> dict[str, Any]:
    if action not in {"read", "complete", "snooze", "dismiss"}:
        raise ValueError("action must be read, complete, snooze or dismiss.")
    with service._conn() as conn:
        note = db.one(conn, "SELECT * FROM notifications WHERE notification_id = ? AND farmer_id = ?",
                      (notification_id, farmer_id))
        if not note:
            raise ValueError("Notification not found.")
        stamp = now_iso()
        if action == "read":
            conn.execute("UPDATE notifications SET status = 'read', read_at = ? WHERE id = ?", (stamp, note["id"]))
        elif action == "complete":
            conn.execute("UPDATE notifications SET status = 'completed', completed_at = ? WHERE id = ?", (stamp, note["id"]))
        elif action == "snooze":
            until = (datetime.now(IST) + timedelta(minutes=max(5, min(minutes, 1440)))).isoformat(timespec="seconds")
            conn.execute(
                "UPDATE notifications SET status = 'pending', snoozed_until = ?, scheduled_at = ? WHERE id = ?",
                (until, until, note["id"]),
            )
        else:
            conn.execute("UPDATE notifications SET status = 'dismissed', dismissed_at = ? WHERE id = ?", (stamp, note["id"]))
        conn.execute(
            "INSERT INTO notification_history (notification_id, action, at) VALUES (?, ?, ?)",
            (notification_id, action, stamp),
        )
        updated = db.one(conn, "SELECT * FROM notifications WHERE id = ?", (note["id"],)) or {}
    updated["source_urls"] = json.loads(updated.get("source_urls") or "[]")
    return updated


def history(service: FarmService, farmer_id: int) -> list[dict[str, Any]]:
    with service._conn() as conn:
        return db.rows(
            conn,
            "SELECT h.*, n.title, n.category FROM notification_history h"
            " JOIN notifications n ON n.notification_id = h.notification_id"
            " WHERE n.farmer_id = ? ORDER BY h.at DESC LIMIT 100",
            (farmer_id,),
        )


async def scheduler_loop(interval_seconds: int = 900) -> None:
    service = FarmService()
    while True:
        try:
            await generate_all(service)
        except asyncio.CancelledError:
            raise
        except Exception:
            pass
        await asyncio.sleep(interval_seconds)


def scheduler_disabled() -> bool:
    return os.getenv("RAITHA_DISABLE_SCHEDULER", "").strip() in {"1", "true", "yes"}
