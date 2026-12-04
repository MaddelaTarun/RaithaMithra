"""Farm plan lifecycle: create from voice text, refresh, complete tasks."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from backend.farm import storage
from backend.farm.crops import crop_display_name
from backend.farm.parser import parse_date, parse_farm_text
from backend.farm.planner import MONTH_NAMES, build_tasks, weather_adjusted_tasks
from backend.tools.weather import get_weather_forecast

NEEDS_CROP = {
    "en": "I could not understand the crop. Please say, for example: I want to grow potato on 2 acres in Kolar.",
    "hi": "फसल समझ नहीं आई। ऐसे कहें: मैं कोलार में 2 एकड़ में आलू उगाना चाहता हूं।",
    "kn": "ಬೆಳೆ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಹೀಗೆ ಹೇಳಿ: ನಾನು ಕೋಲಾರದಲ್ಲಿ 2 ಎಕರೆಯಲ್ಲಿ ಆಲೂಗಡ್ಡೆ ಬೆಳೆಯಲು ಬಯಸುತ್ತೇನೆ.",
    "ta": "பயிர் புரியவில்லை. இப்படிச் சொல்லுங்கள்: நான் கோலாரில் 2 ஏக்கரில் உருளைக்கிழங்கு பயிரிட விரும்புகிறேன்.",
}

TASK_LABELS = {
    "en": {
        "prepare": "prepare the field", "sowing": "sow {crop}", "watering": "water {crop}",
        "spraying": "spray {crop}", "weeding": "remove weeds", "fertilizer": "add fertilizer",
    },
    "hi": {
        "prepare": "खेत तैयार करें", "sowing": "{crop} बोएं", "watering": "{crop} को पानी दें",
        "spraying": "{crop} पर छिड़काव करें", "weeding": "खरपतवार निकालें", "fertilizer": "खाद डालें",
    },
    "kn": {
        "prepare": "ಹೊಲ ಸಿದ್ಧಪಡಿಸಿ", "sowing": "{crop} ಬಿತ್ತಿ", "watering": "{crop} ಗೆ ನೀರು ಹಾಕಿ",
        "spraying": "{crop} ಗೆ ಸಿಂಪಡಿಸಿ", "weeding": "ಕಳೆ ತೆಗೆಯಿರಿ", "fertilizer": "ಗೊಬ್ಬರ ಹಾಕಿ",
    },
    "ta": {
        "prepare": "நிலத்தை தயார் செய்யுங்கள்", "sowing": "{crop} விதைக்கவும்", "watering": "{crop} க்கு தண்ணீர் ஊற்றுங்கள்",
        "spraying": "{crop} தெளிக்கவும்", "weeding": "களை எடுங்கள்", "fertilizer": "உரம் இடுங்கள்",
    },
}

SUMMARY = {
    "en": "Saved: {area}{crop} in {location}. I added {count} small tasks. First task: {task} on {date}.",
    "hi": "सेव हो गया: {location} में {area}{crop}। मैंने {count} छोटे काम जोड़े हैं। पहला काम: {date} को {task}।",
    "kn": "ಉಳಿಸಲಾಗಿದೆ: {location} ನಲ್ಲಿ {area}{crop}. ನಾನು {count} ಸಣ್ಣ ಕೆಲಸಗಳನ್ನು ಸೇರಿಸಿದ್ದೇನೆ. ಮೊದಲ ಕೆಲಸ: {date} ರಂದು {task}.",
    "ta": "சேமிக்கப்பட்டது: {location} இல் {area}{crop}. நான் {count} சிறிய வேலைகளைச் சேர்த்துள்ளேன். முதல் வேலை: {date} அன்று {task}.",
}

DONE_TEXT = {
    "en": "Done! {done} of {total} tasks finished. Next: {task} on {date}.",
    "hi": "हो गया! {total} में से {done} काम पूरे। अगला: {date} को {task}।",
    "kn": "ಆಯಿತು! {total} ರಲ್ಲಿ {done} ಕೆಲಸ ಮುಗಿದಿದೆ. ಮುಂದಿನದು: {date} ರಂದು {task}.",
    "ta": "முடிந்தது! {total} இல் {done} வேலை முடிந்தது. அடுத்தது: {date} அன்று {task}.",
}

ALL_DONE = {
    "en": "All tasks are done. Great work!",
    "hi": "सारे काम पूरे हो गए। बहुत बढ़िया!",
    "kn": "ಎಲ್ಲಾ ಕೆಲಸಗಳು ಮುಗಿದಿವೆ. ಚೆನ್ನಾಗಿದೆ!",
    "ta": "எல்லா வேலைகளும் முடிந்துவிட்டன. நல்ல வேலை!",
}

POSTPONE_TEXT = {
    "en": "Okay. Do this on {date}: {task}.",
    "hi": "ठीक है। {date} को यह करें: {task}।",
    "kn": "ಸರಿ. {date} ರಂದು ಇದನ್ನು ಮಾಡಿ: {task}.",
    "ta": "சரி. {date} அன்று இதைச் செய்யுங்கள்: {task}.",
}

SOWN_TEXT = {
    "en": "Sowing saved for today. Watering and spraying tasks are now set from this date.",
    "hi": "बुवाई आज के लिए दर्ज हो गई। पानी और छिड़काव के काम अब इसी तारीख से तय हुए हैं।",
    "kn": "ಬಿತ್ತನೆ ಇಂದಿಗೆ ದಾಖಲಾಗಿದೆ. ನೀರು ಮತ್ತು ಸಿಂಪಡಣೆ ಕೆಲಸಗಳು ಈಗ ಈ ದಿನಾಂಕದಿಂದ ನಿಗದಿಯಾಗಿವೆ.",
    "ta": "விதைப்பு இன்றைக்கு பதிவானது. நீர் மற்றும் தெளிப்பு வேலைகள் இப்போது இந்த தேதியிலிருந்து திட்டமிடப்பட்டுள்ளன.",
}


def _task_label(task: dict[str, Any], crop: str, lang: str) -> str:
    labels = TASK_LABELS.get(lang, TASK_LABELS["en"])
    template = labels.get(task.get("kind", ""), task.get("kind", "task"))
    return template.format(crop=crop)


def _fmt_date(value: str | None, lang: str) -> str:
    parsed = parse_date(value or "")
    if parsed is None:
        return value or ""
    names = MONTH_NAMES.get(lang, MONTH_NAMES["en"])
    return f"{parsed.day} {names[parsed.month - 1]}"


def _area_phrase(area: Any, lang: str) -> str:
    if area is None:
        return ""
    try:
        value = float(area)
    except (TypeError, ValueError):
        return ""
    unit = {"en": "acres of ", "hi": "एकड़ ", "kn": "ಎಕರೆ ", "ta": "ஏக்கர் "}.get(lang, "acres of ")
    return f"{value:g} {unit}"


def _payload(plot: dict[str, Any] | None, lang: str) -> dict[str, Any]:
    if plot is None:
        return {
            "ok": True,
            "plot": None,
            "tasks": [],
            "next_task": None,
            "progress": {"done": 0, "total": 0},
            "due_count": 0,
            "today": date.today().isoformat(),
        }

    tasks = plot.get("tasks", [])
    pending = [task for task in tasks if task.get("status") == "pending"]
    done = len([task for task in tasks if task.get("status") == "done"])
    today = date.today()
    due_count = len([
        task for task in pending
        if (parse_date(task.get("due_date", "")) or today) <= today
    ])
    return {
        "ok": True,
        "plot": {
            "id": plot.get("id"),
            "crop": plot.get("crop"),
            "crop_key": plot.get("crop_key"),
            "crop_name": crop_display_name(plot.get("crop_key", ""), lang),
            "area_acres": plot.get("area_acres"),
            "location": plot.get("location"),
            "stage": plot.get("stage"),
            "sowing_date": plot.get("sowing_date"),
        },
        "tasks": tasks,
        "next_task": pending[0] if pending else None,
        "progress": {"done": done, "total": len(tasks)},
        "due_count": due_count,
        "today": today.isoformat(),
    }


async def create_plan(text: str, lang: str, farmer_id: str) -> dict[str, Any]:
    lang = lang if lang in NEEDS_CROP else "en"
    parsed = await parse_farm_text(text, lang)
    crop_key = parsed.get("crop_key")
    if not crop_key:
        return {
            "ok": False,
            "needs": "crop",
            "message": NEEDS_CROP[lang],
            "parsed": parsed,
        }

    today = date.today()
    sowing = parse_date(parsed.get("sowing_date")) or today
    stage = parsed.get("stage") or "planning"
    if stage == "growing" and sowing > today:
        # "I have already planted" without a date: estimate an established crop.
        sowing = today - timedelta(days=20)

    plot = {
        "crop": crop_key.replace("_", " ").title(),
        "crop_key": crop_key,
        "area_acres": parsed.get("area_acres"),
        "location": parsed.get("location") or "Kolar",
        "stage": stage,
        "sowing_date": sowing.isoformat(),
    }
    tasks = build_tasks(plot, today)
    storage.replace_farm(farmer_id, plot, tasks)
    refreshed = storage.get_farm(farmer_id)
    payload = _payload(refreshed, lang)

    crop_name = crop_display_name(crop_key, lang)
    first = payload.get("next_task") or {}
    summary = SUMMARY[lang].format(
        area=_area_phrase(plot.get("area_acres"), lang),
        crop=crop_name,
        location=plot["location"],
        count=len(tasks),
        task=_task_label(first, crop_name, lang) if first else "",
        date=_fmt_date(first.get("due_date", ""), lang),
    )
    payload["summary"] = summary
    payload["parsed"] = parsed
    return payload


async def _refresh_weather_windows(plot: dict[str, Any], lang: str) -> dict[str, Any]:
    pending = [dict(task) for task in plot.get("tasks", []) if task.get("status") == "pending"]
    today = date.today()
    needs_weather = any(
        task.get("kind") in {"watering", "spraying"}
        and (parse_date(task.get("due_date", "")) or today) <= today + timedelta(days=4)
        for task in pending
    )
    if not needs_weather:
        return plot

    weather = await get_weather_forecast(plot.get("location") or "Kolar")
    if weather.get("error"):
        return plot

    before = {task["id"]: task.get("due_date") for task in pending}
    adjusted = weather_adjusted_tasks(pending, weather, today)
    for task in adjusted:
        if before.get(task.get("id")) != task.get("due_date"):
            storage.move_task(int(task["id"]), task["due_date"], task.get("detail"))
    return storage.get_farm(plot.get("farmer_id", "")) or plot


async def get_plan(farmer_id: str, lang: str) -> dict[str, Any]:
    lang = lang if lang in NEEDS_CROP else "en"
    plot = storage.get_farm(farmer_id)
    if plot is not None:
        plot = await _refresh_weather_windows(plot, lang)
    return _payload(plot, lang)


def _reanchor_after_sowing(farmer_id: str, plot: dict[str, Any]) -> dict[str, Any] | None:
    """Sowing happened today: start growing and rebuild pending tasks from today."""
    today = date.today()
    storage.set_plot_stage(farmer_id, "growing", today.isoformat())
    plot = dict(plot)
    plot["stage"] = "growing"
    plot["sowing_date"] = today.isoformat()
    plot["tasks"] = []
    storage.replace_pending_tasks(farmer_id, int(plot["id"]), build_tasks(plot, today))
    return storage.get_farm(farmer_id)


async def complete_task(task_id: int, farmer_id: str, lang: str) -> dict[str, Any]:
    lang = lang if lang in NEEDS_CROP else "en"
    storage.complete_task(task_id, farmer_id)
    plot = storage.get_farm(farmer_id)
    if plot is None:
        return _payload(None, lang)

    done_task = next(
        (task for task in plot.get("tasks", []) if str(task.get("id")) == str(task_id)),
        None,
    )
    just_sown = bool(
        done_task
        and done_task.get("kind") == "sowing"
        and plot.get("stage") != "growing"
    )
    if just_sown:
        refreshed = _reanchor_after_sowing(farmer_id, plot)
        if refreshed is not None:
            plot = refreshed

    payload = _payload(plot, lang)
    if just_sown:
        payload["just_sown"] = True
        payload["notice"] = SOWN_TEXT[lang]
    next_task = payload.get("next_task")
    crop_name = payload.get("plot", {}).get("crop_name", "") if payload.get("plot") else ""

    if next_task:
        payload["summary"] = DONE_TEXT[lang].format(
            done=payload["progress"]["done"],
            total=payload["progress"]["total"],
            task=_task_label(next_task, crop_name, lang),
            date=_fmt_date(next_task.get("due_date", ""), lang),
        )
    else:
        payload["summary"] = ALL_DONE[lang]
    return payload


async def postpone_task(task_id: int, farmer_id: str, lang: str) -> dict[str, Any]:
    lang = lang if lang in NEEDS_CROP else "en"
    plot = storage.get_farm(farmer_id)
    if plot is None:
        return _payload(None, lang)

    task = next(
        (item for item in plot.get("tasks", []) if str(item.get("id")) == str(task_id)),
        None,
    )
    if not task or task.get("status") != "pending":
        return _payload(plot, lang)

    due = parse_date(task.get("due_date", "")) or date.today()
    target = max(date.today() + timedelta(days=1), due + timedelta(days=1))
    storage.move_task(int(task_id), target.isoformat())
    plot = storage.get_farm(farmer_id)
    payload = _payload(plot, lang)

    crop_name = payload.get("plot", {}).get("crop_name", "") if payload.get("plot") else ""
    payload["summary"] = POSTPONE_TEXT[lang].format(
        task=_task_label(task, crop_name, lang),
        date=_fmt_date(target.isoformat(), lang),
    )
    return payload
