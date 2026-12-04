"""LLM Brain + Tool-Calling Agent powered by Google Gemini (google-genai), with resilient fallbacks."""

import asyncio
import re
import time
from typing import Any

from google import genai
from google.genai import types

from backend.config import get_settings
from backend.rag.store import RagStore, extract_crops
from backend.tools.mandi import COMMODITY_ALIASES, MARKET_ALIASES, get_mandi_price
from backend.tools.weather import get_weather_forecast

FALLBACK_TEXT = {
    "en": (
        "Sorry, I can only help with weather, government schemes, crop guides, and mandi prices. "
        "Please ask me about one of those — for example, 'Can I spray today?'"
    ),
    "hi": (
        "क्षमा करें, मैं केवल मौसम, सरकारी योजनाओं, फसल सलाह और मंडी भाव में मदद कर सकता हूँ। "
        "कृपया इनमें से कुछ पूछें — जैसे, 'क्या मैं आज छिड़काव कर सकता हूँ?'"
    ),
    "kn": (
        "ಕ್ಷಮಿಸಿ, ನಾನು ಹವಾಮಾನ, ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು, ಬೆಳೆ ಸಲಹೆ ಮತ್ತು ಮಂಡಿ ಬೆಲೆಗಳ ಬಗ್ಗೆ ಮಾತ್ರ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ. "
        "ದಯವಿಟ್ಟು ಅವುಗಳಲ್ಲಿ ಒಂದನ್ನು ಕೇಳಿ — ಉದಾಹರಣೆಗೆ, 'ಇಂದು ಸಿಂಪಡಣೆ ಮಾಡಬಹುದೇ?'"
    ),
    "ta": (
        "மன்னிக்கவும், நான் வானிலை, அரசு திட்டங்கள், பயிர் வழிகாட்டல் மற்றும் மண்டி விலைகள் பற்றி மட்டுமே உதவ முடியும். "
        "அவற்றில் ஒன்றைக் கேளுங்கள் — உதாரணமாக, 'இன்று தெளிக்கலாமா?'"
    ),
}

PESTICIDE_SAFETY_TEXT = {
    "en": (
        "I cannot recommend chemical pesticides or dosages. For safe pest diagnosis and exact dosage guidance, "
        "please call the toll-free Kisan Call Centre at 1800-180-1551 or visit your nearest Krishi Vigyan Kendra. "
        "Source: Kisan Call Centre 1800-180-1551 and ICAR advisory."
    ),
    "hi": (
        "मैं रासायनिक कीटनाशक या उनकी मात्रा की सलाह नहीं दे सकता। सुरक्षित कीट पहचान और सही मात्रा के लिए "
        "कृपया टोल-फ्री किसान कॉल सेंटर 1800-180-1551 पर कॉल करें या नजदीकी कृषि विज्ञान केंद्र जाएं। "
        "स्रोत: किसान कॉल सेंटर 1800-180-1551 और ICAR सलाह।"
    ),
    "kn": (
        "ರಾಸಾಯನಿಕ ಕೀಟನಾಶಕಗಳು ಅಥವಾ ಅವುಗಳ ಪ್ರಮಾಣವನ್ನು ನಾನು ಶಿಫಾರಸು ಮಾಡಲು ಸಾಧ್ಯವಿಲ್ಲ. ಸುರಕ್ಷಿತ ಕೀಟ ರೋಗನಿರ್ಣಯ ಮತ್ತು ನಿಖರ ಪ್ರಮಾಣಕ್ಕಾಗಿ "
        "ದಯವಿಟ್ಟು ಉಚಿತ ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್ 1800-180-1551 ಗೆ ಕರೆ ಮಾಡಿ ಅಥವಾ ಹತ್ತಿರದ ಕೃಷಿ ವಿಜ್ಞಾನ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ. "
        "ಮೂಲ: ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್ 1800-180-1551 ಮತ್ತು ICAR ಸಲಹೆ."
    ),
    "ta": (
        "ரசாயன பூச்சிக்கொல்லிகள் அல்லது அவற்றின் அளவை நான் பரிந்துரைக்க முடியாது. பாதுகாப்பான பூச்சி ஆலோசனைக்கும் சரியான அளவிற்கும் "
        "இலவச கிசான் அழைப்பு மையம் 1800-180-1551 ஐ அழைக்கவும் அல்லது அருகிலுள்ள வேளாண் அறிவியல் மையத்தை அணுகவும். "
        "ஆதாரம்: கிசான் அழைப்பு மையம் 1800-180-1551 மற்றும் ICAR வழிகாட்டல்."
    ),
}

PESTICIDE_SOURCES = [
    {
        "initial": "K",
        "title": "Kisan Call Centre (1800-180-1551) — Farmer Helpline",
        "domain": "agricoop.gov.in",
        "url": "https://agricoop.gov.in/",
        "tagKey": "sourceOfficial",
    },
    {
        "initial": "I",
        "title": "ICAR — Weather & Spraying Advisory",
        "domain": "icar.org.in",
        "url": "https://icar.org.in/",
        "tagKey": "sourceGuide",
    },
]

LANG_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
    "ta": "Tamil",
}

PESTICIDE_TERMS = (
    "pesticide", "insecticide", "fungicide", "herbicide", "weedicide",
    "dosage", "dose", "ml/l", "ml per", "gram per", "chemical spray",
    "chlorpyrifos", "imidacloprid", "mancozeb", "glyphosate", "neem oil dosage",
    "which chemical", "what to spray", "which spray",
    "ಕೀಟನಾಶಕ", "ಪ್ರಮಾಣ", "ಔಷಧಿ", "ರಾಸಾಯನಿಕ",
    "कीटनाशक", "दवा", "मात्रा", "रासायनिक",
    "பூச்சிக்கொல்லி", "மருந்து", "அளவு", "ரசாயன",
)

WEATHER_TERMS = (
    "weather", "rain", "forecast", "temperature", "wind", "humid", "spray today",
    "can i spray", "irrigate", "irrigation", "monsoon", "shower",
    "मौसम", "बारिश", "वर्षा", "तापमान", "छिड़काव", "सिंचाई",
    "ಹವಾಮಾನ", "ಮಳೆ", "ತಾಪಮಾನ", "ಸಿಂಪಡಣೆ", "ನೀರಾವರಿ",
    "வானிலை", "மழை", "வெப்பநிலை", "தெளிக்க", "நீர்ப்பாசனம்",
)

MANDI_TERMS = (
    "mandi", "apmc", "price", "rate", "cost", "bhav", "market", "quintal",
    "मंडी", "भाव", "दाम", "कीमत", "रेट",
    "ಮಂಡಿ", "ಬೆಲೆ", "ದರ", "ಮಾರುಕಟ್ಟೆ",
    "மண்டி", "விலை", "சந்தை",
)

KNOWN_MARKETS = (
    "Kolar", "Bengaluru", "Mysuru", "Mandya", "Hubballi", "Chitradurga", "Nashik",
    "Bangalore", "Mysore", "Hubli",
)

SYSTEM_PROMPT = """You are RaithaMithra, a voice-first farming assistant for Indian farmers.
You ONLY answer questions about:
1. Weather forecasts and spraying/irrigation timing (use `weather_lookup`)
2. Mandi/APMC crop prices (use `mandi_price_lookup`)
3. Indian government farming schemes, crop cultivation guides, and farmer helplines (use `knowledge_search`)

Strict rules:
- Always call the appropriate tool(s) before answering. Never invent prices, scheme amounts, dates, or weather forecasts.
- Never answer a question about one crop using information from a different crop (for example, never answer a sugarcane question with paddy, ragi, or tomato data).
- When calling `mandi_price_lookup`, pass `market=""` if the user did not specify a market; if the user specified a market, pass that exact market.
- For mandi price answers, always state the crop, market, price, date, and source. Never invent missing prices.
- If a question is outside farming, weather, schemes, or mandi prices (e.g., cricket, movies, politics, general trivia), DO NOT answer it. Respond ONLY with the exact token: OUT_OF_SCOPE
- Never recommend chemical pesticide names or dosages. For pest/chemical dosages, call `knowledge_search` and direct the farmer to Kisan Call Centre 1800-180-1551 or local KVK.
- Keep your spoken answer to 2 or 3 short, clear sentences in {lang_name}.
- Plain text only: NO markdown, NO bullet points, NO asterisks, NO numbered lists.
- Mention the source briefly at the end (for example, "Source: Open-Meteo" or "Source: pmkisan.gov.in").
- If `mandi_price_lookup` returns `is_sample: true`, clearly note that it is sample reference data, not a live feed.
- If a tool returns an error or no relevant data is found, state that honestly in {lang_name} without guessing or inventing a source.
"""

GENERIC_LOCATION_STOPWORDS = {
    "mandi", "market", "apmc", "today", "price", "prices", "rate", "rates",
    "india", "karnataka", "maharashtra", "tamil", "hindi", "kannada", "english",
    "crop", "crops", "farm", "farming", "grow", "growing", "weather", "rain",
    "my", "the", "our", "this", "that", "nearby", "nearest", "local", "any", "all",
}


def _strip_markdown(text: str) -> str:
    cleaned = re.sub(r"[*_`#>-]+", " ", text or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _is_pesticide_query(text: str) -> bool:
    q = (text or "").lower()
    return any(term in q for term in PESTICIDE_TERMS)


def _is_weather_query(text: str) -> bool:
    q = (text or "").lower()
    return any(term in q for term in WEATHER_TERMS)


def _is_mandi_query(text: str) -> bool:
    q = (text or "").lower()
    return any(term in q for term in MANDI_TERMS)


def _extract_location(text: str, default: str = "") -> str:
    q = (text or "").lower()
    for alias, norm in MARKET_ALIASES.items():
        if alias.isascii():
            if re.search(r"\b" + re.escape(alias.lower()) + r"\b", q):
                return norm
        elif alias.lower() in q:
            return norm
    for mkt in KNOWN_MARKETS:
        if re.search(r"\b" + re.escape(mkt.lower()) + r"\b", q):
            return MARKET_ALIASES.get(mkt.lower(), mkt)

    # Fallback: extract "<City> mandi" or "in/at <City>" when user names another market.
    m_mandi = re.search(r"\b([a-z][a-z]{2,20})\s+(?:mandi|apmc|market)\b", q)
    if m_mandi:
        cand = m_mandi.group(1).strip()
        if cand not in GENERIC_LOCATION_STOPWORDS and cand not in COMMODITY_ALIASES:
            return cand.title()

    m_prep = re.search(
        r"\b(?:in|at|for|from)\s+([a-z][a-z\s]{1,22}?)(?:\s+(?:mandi|market|apmc|today|price|prices|rate|rates)|[?.!,]|$)",
        q,
    )
    if m_prep:
        cand = re.sub(r"\s+", " ", m_prep.group(1)).strip()
        words = cand.split()
        if words and all(w not in GENERIC_LOCATION_STOPWORDS and w not in COMMODITY_ALIASES for w in words):
            return cand.title()

    return default


def _extract_commodity(text: str) -> str:
    q = (text or "").lower()
    # Check longer alias keys first and use word boundaries for ASCII aliases
    # so e.g. "rice" never matches inside "price".
    for alias in sorted(COMMODITY_ALIASES.keys(), key=len, reverse=True):
        if alias.isascii():
            if re.search(r"\b" + re.escape(alias) + r"\b", q):
                return COMMODITY_ALIASES[alias]
        elif alias in q:
            return COMMODITY_ALIASES[alias]
    return ""


def _summarize_sentences(text: str, max_sentences: int = 2) -> str:
    clean = re.sub(r"\s+", " ", (text or "").strip())
    clean = re.sub(r"^\d+\s*\|\s*P\s*a\s*g\s*e\s*", "", clean, flags=re.I)
    parts = re.split(r"(?<!\bSl)(?<!\bNo)(?<!\bRs)(?<!\bDr)(?<!\bFig)(?<=[.!?।])\s+", clean)
    chosen = [p.strip() for p in parts if len(p.strip()) > 15][:max_sentences]
    summary = " ".join(chosen) or clean[:260]
    if len(summary) > 320:
        summary = summary[:317].rsplit(" ", 1)[0] + "..."
    return summary


def weather_lookup(location: str = "Kolar") -> dict[str, Any]:
    """Get a 3-day weather forecast and spraying advisory for an Indian town or district.

    Args:
        location: City, town, or district name in India (e.g., Kolar, Bengaluru, Nashik).
    """
    return {"location": location}


def mandi_price_lookup(commodity: str = "Tomato", market: str = "") -> dict[str, Any]:
    """Get today's mandi/APMC min, modal, and max prices per quintal for a crop.

    Args:
        commodity: Crop or vegetable name (e.g., Tomato, Ragi, Onion, Potato, Maize, Groundnut, Paddy, Sugarcane).
        market: Optional mandi/APMC market name (leave empty if user did not specify a market).
    """
    return {"commodity": commodity, "market": market}


def knowledge_search(query: str) -> dict[str, Any]:
    """Search curated official government farming schemes, crop guides, and helpline documents.

    Args:
        query: Search query in English (translate Kannada/Hindi/Tamil terms to English keywords and scheme names, e.g. 'PM-KISAN annual amount installments').
    """
    return {"query": query}


class FarmingAgent:
    """Bounded tool-calling agent with RAG grounding, safety rules, and confidence gating."""

    def __init__(self, rag_store: RagStore | None = None) -> None:
        self.settings = get_settings()
        self.rag = rag_store or RagStore()

    async def answer(
        self,
        question: str,
        lang: str = "en",
        stt_ms: int | None = None,
    ) -> dict[str, Any]:
        """Single backend contract: answer(question, lang) -> {text, sources, tools, confidence, is_fallback, timings_ms}."""
        clean_q = (question or "").strip()
        target_lang = lang if lang in LANG_NAMES else "en"

        if not clean_q:
            return self._fallback_response(target_lang, stt_ms=stt_ms, check_ms=5)

        if not self.settings.gemini_api_key:
            return await self._offline_answer(clean_q, target_lang, stt_ms=stt_ms)

        client = genai.Client(api_key=self.settings.gemini_api_key)
        system_instruction = SYSTEM_PROMPT.format(lang_name=LANG_NAMES[target_lang])
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[weather_lookup, mandi_price_lookup, knowledge_search],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.2,
        )

        contents: list[types.Content] = [
            types.Content(role="user", parts=[types.Part.from_text(text=clean_q)])
        ]

        tools_used: list[str] = []
        sources_map: dict[str, dict[str, Any]] = {}
        rag_scores: list[float] = []
        fetch_ms = 0
        retrieve_ms = 0
        gen_ms = 0
        has_live_tool_data = False

        try:
            for _ in range(3):
                t_llm = time.perf_counter()
                response = None
                for attempt in range(2):
                    try:
                        response = await client.aio.models.generate_content(
                            model=self.settings.gemini_model,
                            contents=contents,
                            config=config,
                        )
                        break
                    except Exception as llm_exc:
                        err_msg = str(llm_exc)
                        if attempt == 0 and ("503" in err_msg or "UNAVAILABLE" in err_msg or "429" in err_msg):
                            await asyncio.sleep(1.0)
                            continue
                        raise
                gen_ms += int((time.perf_counter() - t_llm) * 1000)

                if not response.function_calls:
                    raw_text = (response.text or "").strip()
                    if "OUT_OF_SCOPE" in raw_text:
                        if _is_pesticide_query(clean_q):
                            return self._pesticide_safety_response(
                                target_lang, stt_ms=stt_ms, retrieve_ms=retrieve_ms, check_ms=gen_ms
                            )
                        return self._fallback_response(target_lang, stt_ms=stt_ms, check_ms=gen_ms)

                    # Confidence gate: if only RAG was used and top score is below threshold
                    if rag_scores and not has_live_tool_data:
                        top_score = max(rag_scores)
                        if top_score < self.settings.rag_confidence_threshold:
                            if _is_pesticide_query(clean_q):
                                return self._pesticide_safety_response(
                                    target_lang, stt_ms=stt_ms, retrieve_ms=retrieve_ms, check_ms=gen_ms
                                )
                            return self._fallback_response(
                                target_lang,
                                stt_ms=stt_ms,
                                retrieve_ms=retrieve_ms,
                                check_ms=gen_ms,
                            )

                    if _is_pesticide_query(clean_q) and not sources_map:
                        return self._pesticide_safety_response(
                            target_lang, stt_ms=stt_ms, retrieve_ms=retrieve_ms, check_ms=gen_ms
                        )

                    if not has_live_tool_data and not sources_map:
                        return {
                            "text": _strip_markdown(raw_text) or FALLBACK_TEXT[target_lang],
                            "sources": [],
                            "tools": tools_used or ["intent_router"],
                            "confidence": 0.0,
                            "is_fallback": True,
                            "timings_ms": self._build_timings(
                                stt_ms=stt_ms,
                                retrieve_ms=retrieve_ms,
                                fetch_ms=fetch_ms,
                                gen_ms=gen_ms,
                            ),
                        }

                    confidence = self._compute_confidence(rag_scores, has_live_tool_data)
                    return {
                        "text": _strip_markdown(raw_text) or FALLBACK_TEXT[target_lang],
                        "sources": list(sources_map.values()),
                        "tools": tools_used or ["gemini_llm"],
                        "confidence": confidence,
                        "is_fallback": False,
                        "timings_ms": self._build_timings(
                            stt_ms=stt_ms,
                            retrieve_ms=retrieve_ms,
                            fetch_ms=fetch_ms,
                            gen_ms=gen_ms,
                        ),
                    }

                # Append model's original content (preserves thought_signature for Gemini 2.5+)
                if response.candidates and response.candidates[0].content:
                    contents.append(response.candidates[0].content)
                else:
                    model_parts = [
                        types.Part.from_function_call(name=fc.name, args=dict(fc.args or {}))
                        for fc in response.function_calls
                    ]
                    contents.append(types.Content(role="model", parts=model_parts))

                # Execute each requested tool and append responses
                tool_response_parts: list[types.Part] = []
                for fc in response.function_calls:
                    args = dict(fc.args or {})
                    t_tool = time.perf_counter()
                    if fc.name == "weather_lookup":
                        result = await get_weather_forecast(args.get("location", "Kolar"))
                        fetch_ms += int((time.perf_counter() - t_tool) * 1000)
                        if "weather_api" not in tools_used:
                            tools_used.append("weather_api")
                        if "error" not in result:
                            has_live_tool_data = True
                            src = result.get("source")
                            if src:
                                sources_map[src["url"]] = src
                    elif fc.name == "mandi_price_lookup":
                        result = await get_mandi_price(
                            commodity=args.get("commodity", "Tomato"),
                            market=args.get("market", ""),
                        )
                        fetch_ms += int((time.perf_counter() - t_tool) * 1000)
                        chip = "mandi_sample" if result.get("is_sample", True) else "mandi_live"
                        if chip not in tools_used:
                            tools_used.append(chip)
                        if "error" not in result:
                            has_live_tool_data = True
                            src = result.get("source")
                            if src:
                                sources_map[src["url"]] = src
                    elif fc.name == "knowledge_search":
                        hits = self.rag.search(args.get("query", clean_q), top_k=3)
                        retrieve_ms += int((time.perf_counter() - t_tool) * 1000)
                        if "rag_search" not in tools_used:
                            tools_used.append("rag_search")
                        for h in hits:
                            rag_scores.append(h["score"])
                            if h["score"] >= self.settings.rag_confidence_threshold:
                                page_suffix = f" (p. {h['page_number']})" if h.get("page_number") else ""
                                sources_map[h["url"]] = {
                                    "initial": (h["title"] or "G")[0].upper(),
                                    "title": f"{h['title']}{page_suffix}",
                                    "domain": h["domain"],
                                    "url": h["url"],
                                    "tagKey": h["tagKey"],
                                }
                        result = {"matches": hits}
                    else:
                        result = {"error": f"Unknown tool: {fc.name}"}

                    tool_response_parts.append(
                        types.Part.from_function_response(name=fc.name, response=result)
                    )

                contents.append(types.Content(role="user", parts=tool_response_parts))

            return self._fallback_response(target_lang, stt_ms=stt_ms, check_ms=gen_ms)
        except Exception:
            # Degrade gracefully to local RAG/tools/safe fallback instead of surfacing raw tracebacks.
            return await self._offline_answer(clean_q, target_lang, stt_ms=stt_ms, check_ms=gen_ms)

    async def _offline_answer(
        self,
        clean_q: str,
        target_lang: str,
        stt_ms: int | None = None,
        check_ms: int = 5,
    ) -> dict[str, Any]:
        """Deterministic tool + RAG fallback when GEMINI_API_KEY is unset or Gemini API fails."""
        if _is_pesticide_query(clean_q):
            return self._pesticide_safety_response(target_lang, stt_ms=stt_ms, check_ms=check_ms)

        if _is_weather_query(clean_q):
            t0 = time.perf_counter()
            location = _extract_location(clean_q, default="Kolar")
            w = await get_weather_forecast(location=location)
            fetch_ms = int((time.perf_counter() - t0) * 1000)
            if "error" not in w:
                cur = w.get("current") or {}
                spray = (w.get("spray_advice") or {}).get("recommendation", "")
                temp = cur.get("temperature_c")
                cond = cur.get("condition", "")
                text = (
                    f"In {w['location']}, current weather is {cond} at {temp}°C. {spray} "
                    f"Source: Open-Meteo."
                )
                return {
                    "text": text,
                    "sources": [w["source"]] if w.get("source") else [],
                    "tools": ["weather_api", "offline_fallback"],
                    "confidence": 0.92,
                    "is_fallback": False,
                    "timings_ms": self._build_timings(
                        stt_ms=stt_ms, check_ms=check_ms, fetch_ms=fetch_ms, gen_ms=5
                    ),
                }

        if _is_mandi_query(clean_q):
            t0 = time.perf_counter()
            commodity = _extract_commodity(clean_q)
            market = _extract_location(clean_q, default="")
            if commodity:
                m = await get_mandi_price(commodity=commodity, market=market)
                fetch_ms = int((time.perf_counter() - t0) * 1000)
                if "error" not in m:
                    chip = "mandi_sample" if m.get("is_sample", True) else "mandi_live"
                    source_domain = (m.get("source") or {}).get("domain") or "agmarknet.gov.in"
                    if m.get("live_summary"):
                        text = f"{_strip_markdown(m['live_summary'])} Source: {source_domain}."
                    else:
                        rows_to_show = m.get("markets") if (not market and isinstance(m.get("markets"), list) and len(m["markets"]) > 1) else [m]
                        text = self._format_mandi_text(rows_to_show, target_lang, bool(m.get("is_sample")), source_domain)
                    return {
                        "text": text,
                        "sources": [m["source"]] if m.get("source") else [],
                        "tools": [chip, "offline_fallback"],
                        "confidence": 0.88 if m.get("is_sample") else 0.92,
                        "is_fallback": False,
                        "timings_ms": self._build_timings(
                            stt_ms=stt_ms, check_ms=check_ms, fetch_ms=fetch_ms, gen_ms=5
                        ),
                    }
                return self._not_found_response(
                    target_lang,
                    subject=f"{commodity}" + (f" in {market}" if market else ""),
                    kind="mandi",
                    stt_ms=stt_ms,
                    fetch_ms=fetch_ms,
                    check_ms=check_ms,
                )
            return self._fallback_response(target_lang, stt_ms=stt_ms, check_ms=check_ms)

        t0 = time.perf_counter()
        hits = self.rag.search(clean_q, top_k=3)
        retrieve_ms = int((time.perf_counter() - t0) * 1000)
        if hits and hits[0]["score"] >= self.settings.rag_confidence_threshold:
            top = hits[0]
            sources = []
            seen_urls: set[str] = set()
            for h in hits:
                if h["score"] >= self.settings.rag_confidence_threshold and h["url"] not in seen_urls:
                    seen_urls.add(h["url"])
                    page_suffix = f" (p. {h['page_number']})" if h.get("page_number") else ""
                    sources.append(
                        {
                            "initial": (h["title"] or "G")[0].upper(),
                            "title": f"{h['title']}{page_suffix}",
                            "domain": h["domain"],
                            "url": h["url"],
                            "tagKey": h["tagKey"],
                        }
                    )
            snippet = _summarize_sentences(top["text"], max_sentences=2)
            text = f"{_strip_markdown(snippet)} Source: {top['domain']}."
            return {
                "text": text,
                "sources": sources,
                "tools": ["rag_search", "offline_fallback"],
                "confidence": round(min(0.95, float(top["score"])), 2),
                "is_fallback": False,
                "timings_ms": self._build_timings(
                    stt_ms=stt_ms, check_ms=check_ms, retrieve_ms=retrieve_ms, gen_ms=5
                ),
            }

        query_crops = extract_crops(clean_q)
        if query_crops:
            return self._not_found_response(
                target_lang,
                subject=", ".join(sorted(query_crops)),
                kind="crop",
                stt_ms=stt_ms,
                retrieve_ms=retrieve_ms,
                check_ms=check_ms,
            )

        return self._fallback_response(target_lang, stt_ms=stt_ms, retrieve_ms=retrieve_ms, check_ms=check_ms)

    @staticmethod
    def _format_mandi_text(
        rows: list[dict[str, Any]],
        target_lang: str,
        is_sample: bool,
        source_domain: str,
    ) -> str:
        if len(rows) > 1:
            commodity = rows[0]["commodity"]
            date_str = rows[0].get("date") or "latest"
            parts = [
                f"{r['market']}: min ₹{r['min_price']}, modal ₹{r['modal_price']}, max ₹{r['max_price']}"
                for r in rows[:3]
            ]
            joined = "; ".join(parts)
            if target_lang == "hi":
                note = " यह नमूना संदर्भ डेटा है, लाइव मंडी फ़ीड नहीं।" if is_sample else ""
                return f"विभिन्न मंडियों में {commodity} का भाव ({date_str}): {joined} प्रति क्विंटल।{note} स्रोत: {source_domain}।"
            if target_lang == "kn":
                note = " ಇದು ಮಾದರಿ ಉಲ್ಲೇಖ ಡೇಟಾ, ನೇರ ಮಂಡಿ ಮಾಹಿತಿ ಅಲ್ಲ." if is_sample else ""
                return f"ವಿವಿಧ ಮಂಡಿಗಳಲ್ಲಿ {commodity} ಬೆಲೆ ({date_str}): {joined} ಪ್ರತಿ ಕ್ವಿಂಟಲ್.{note} ಮೂಲ: {source_domain}."
            if target_lang == "ta":
                note = " இது மாதிரி குறிப்பு தரவு, நேரடி மண்டி தகவல் அல்ல." if is_sample else ""
                return f"பல்வேறு மண்டிகளில் {commodity} விலை ({date_str}): {joined} ஒரு குவிண்டால்.{note} ஆதாரம்: {source_domain}."
            note = " This is sample reference data, not a live feed." if is_sample else ""
            return f"{commodity} mandi prices across markets ({date_str}): {joined} per quintal.{note} Source: {source_domain}."

        m = rows[0]
        if target_lang == "hi":
            note = " यह नमूना संदर्भ डेटा है, लाइव मंडी फ़ीड नहीं।" if is_sample else ""
            return (
                f"{m['market']} मंडी में {m['commodity']} का भाव ({m.get('date', 'ताज़ा')}): "
                f"न्यूनतम ₹{m['min_price']}, सामान्य ₹{m['modal_price']}, अधिकतम ₹{m['max_price']} प्रति क्विंटल।"
                f"{note} स्रोत: {source_domain}।"
            )
        if target_lang == "kn":
            note = " ಇದು ಮಾದರಿ ಉಲ್ಲೇಖ ಡೇಟಾ, ನೇರ ಮಂಡಿ ಮಾಹಿತಿ ಅಲ್ಲ." if is_sample else ""
            return (
                f"{m['market']} ಮಂಡಿಯಲ್ಲಿ {m['commodity']} ಬೆಲೆ ({m.get('date', 'ಇತ್ತೀಚಿನ')}): "
                f"ಕನಿಷ್ಠ ₹{m['min_price']}, ಸಾಮಾನ್ಯ ₹{m['modal_price']}, ಗರಿಷ್ಠ ₹{m['max_price']} ಪ್ರತಿ ಕ್ವಿಂಟಲ್."
                f"{note} ಮೂಲ: {source_domain}."
            )
        if target_lang == "ta":
            note = " இது மாதிரி குறிப்பு தரவு, நேரடி மண்டி தகவல் அல்ல." if is_sample else ""
            return (
                f"{m['market']} மண்டியில் {m['commodity']} விலை ({m.get('date', 'சமீபத்திய')}): "
                f"குறைந்தபட்சம் ₹{m['min_price']}, சராசரி ₹{m['modal_price']}, அதிகபட்சம் ₹{m['max_price']} ஒரு குவிண்டால்."
                f"{note} ஆதாரம்: {source_domain}."
            )
        note = " This is sample reference data, not a live feed." if is_sample else ""
        return (
            f"{m['commodity']} price in {m['market']} mandi ({m.get('date', 'latest')}): "
            f"min ₹{m['min_price']}, modal ₹{m['modal_price']}, max ₹{m['max_price']} per quintal."
            f"{note} Source: {source_domain}."
        )

    def _not_found_response(
        self,
        lang: str,
        subject: str,
        kind: str,
        stt_ms: int | None = None,
        retrieve_ms: int = 0,
        fetch_ms: int = 0,
        check_ms: int = 0,
    ) -> dict[str, Any]:
        if kind == "mandi":
            templates = {
                "en": f"No verified mandi price data was found for {subject}. Please check another market or call Kisan Call Centre 1800-180-1551.",
                "hi": f"{subject} के लिए सत्यापित मंडी भाव उपलब्ध नहीं है। कृपया दूसरी मंडी देखें या किसान कॉल सेंटर 1800-180-1551 पर कॉल करें।",
                "kn": f"{subject} ಗೆ ದೃಢೀಕೃತ ಮಂಡಿ ಬೆಲೆ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಬೇರೆ ಮಂಡಿ ಪರಿಶೀಲಿಸಿ ಅಥವಾ ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್ 1800-180-1551 ಗೆ ಕರೆ ಮಾಡಿ.",
                "ta": f"{subject} க்கான சரிபார்க்கப்பட்ட மண்டி விலை தகவல் கிடைக்கவில்லை. வேறு சந்தையைப் பார்க்கவும் அல்லது கிசான் அழைப்பு மையம் 1800-180-1551 ஐ அழைக்கவும்.",
            }
        else:
            templates = {
                "en": f"No verified information was found for {subject} in the knowledge base. Please call Kisan Call Centre 1800-180-1551 for crop-specific guidance.",
                "hi": f"ज्ञान भंडार में {subject} से संबंधित सत्यापित जानकारी नहीं मिली। फसल-विशिष्ट सलाह के लिए किसान कॉल सेंटर 1800-180-1551 पर कॉल करें।",
                "kn": f"ಜ್ಞಾನಕೋಶದಲ್ಲಿ {subject} ಕುರಿತು ದೃಢೀಕೃತ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ. ಬೆಳೆ-ನಿರ್ದಿಷ್ಟ ಮಾರ್ಗದರ್ಶನಕ್ಕಾಗಿ ಕಿಸಾನ್ ಕಾಲ್ ಸೆಂಟರ್ 1800-180-1551 ಗೆ ಕರೆ ಮಾಡಿ.",
                "ta": f"அறிவுத் தொகுப்பில் {subject} தொடர்பான சரிபார்க்கப்பட்ட தகவல் கிடைக்கவில்லை. பயிர் வழிகாட்டலுக்கு கிசான் அழைப்பு மையம் 1800-180-1551 ஐ அழைக்கவும்.",
            }
        return {
            "text": templates.get(lang, templates["en"]),
            "sources": [],
            "tools": ["rag_search" if kind == "crop" else "mandi_lookup"],
            "confidence": 0.0,
            "is_fallback": True,
            "timings_ms": self._build_timings(
                stt_ms=stt_ms, retrieve_ms=retrieve_ms, fetch_ms=fetch_ms, check_ms=check_ms
            ),
        }

    def _pesticide_safety_response(
        self,
        lang: str,
        stt_ms: int | None = None,
        retrieve_ms: int = 0,
        check_ms: int = 0,
    ) -> dict[str, Any]:
        return {
            "text": PESTICIDE_SAFETY_TEXT.get(lang, PESTICIDE_SAFETY_TEXT["en"]),
            "sources": list(PESTICIDE_SOURCES),
            "tools": ["safety_guard", "rag_search"],
            "confidence": 0.92,
            "is_fallback": False,
            "timings_ms": self._build_timings(
                stt_ms=stt_ms,
                retrieve_ms=retrieve_ms,
                check_ms=check_ms or 5,
            ),
        }

    @staticmethod
    def _compute_confidence(rag_scores: list[float], has_live_tool_data: bool) -> float:
        if has_live_tool_data and rag_scores:
            return round(min(0.98, max(0.85, max(rag_scores))), 2)
        if has_live_tool_data:
            return 0.92
        if rag_scores:
            return round(min(0.98, max(0.0, max(rag_scores))), 2)
        return 0.0

    def _fallback_response(
        self,
        lang: str,
        stt_ms: int | None = None,
        retrieve_ms: int = 0,
        check_ms: int = 0,
    ) -> dict[str, Any]:
        return {
            "text": FALLBACK_TEXT.get(lang, FALLBACK_TEXT["en"]),
            "sources": [],
            "tools": ["intent_router"],
            "confidence": 0.0,
            "is_fallback": True,
            "timings_ms": self._build_timings(
                stt_ms=stt_ms,
                retrieve_ms=retrieve_ms,
                check_ms=check_ms,
            ),
        }

    @staticmethod
    def _build_timings(
        stt_ms: int | None = None,
        retrieve_ms: int = 0,
        fetch_ms: int = 0,
        gen_ms: int = 0,
        check_ms: int = 0,
    ) -> list[list[Any]]:
        rows: list[list[Any]] = []
        if stt_ms is not None and stt_ms > 0:
            rows.append(["tStt", stt_ms])
        if check_ms > 0:
            rows.append(["tCheck", check_ms])
        if retrieve_ms > 0:
            rows.append(["tRetrieve", retrieve_ms])
        if fetch_ms > 0:
            rows.append(["tFetch", fetch_ms])
        if gen_ms > 0:
            rows.append(["tGenerate", gen_ms])
        return rows or [["tGenerate", 1]]
