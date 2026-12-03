"""LLM Brain + Tool-Calling Agent powered by Google Gemini (google-genai)."""

import asyncio
import re
import time
from typing import Any

from google import genai
from google.genai import types

from backend.config import get_settings
from backend.farm import chat as farm_chat
from backend.rag.store import RagStore
from backend.tools.mandi import get_mandi_price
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

LANG_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
    "ta": "Tamil",
}

SYSTEM_PROMPT = """You are RaithaMithra, a voice-first farming assistant for Indian farmers.
You ONLY answer questions about:
1. Weather forecasts and spraying/irrigation timing (use `weather_lookup`)
2. Mandi/APMC crop prices (use `mandi_price_lookup`)
3. Indian government farming schemes, crop cultivation guides, and farmer helplines (use `knowledge_search`)

Strict rules:
- Always call the appropriate tool(s) before answering. Never invent prices, scheme amounts, dates, or weather forecasts.
- If a question is outside farming, weather, schemes, or mandi prices (e.g., cricket, movies, politics, general trivia), DO NOT answer it. Respond ONLY with the exact token: OUT_OF_SCOPE
- Never recommend chemical pesticide dosages. For pest/chemical dosages, direct the farmer to Kisan Call Centre 1800-180-1551.
- Keep your spoken answer to 2 or 3 short, clear sentences in {lang_name}.
- Plain text only: NO markdown, NO bullet points, NO asterisks, NO numbered lists.
- Mention the source briefly at the end (for example, "Source: Open-Meteo" or "Source: pmkisan.gov.in").
- If a tool returns an error or no relevant data is found, state that honestly in {lang_name} without guessing or inventing a source.
"""


def _strip_markdown(text: str) -> str:
    cleaned = re.sub(r"[*_`#>-]+", " ", text or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def weather_lookup(location: str = "Kolar") -> dict[str, Any]:
    """Get a 3-day weather forecast and spraying advisory for an Indian town or district.

    Args:
        location: City, town, or district name in India (e.g., Kolar, Bengaluru, Nashik).
    """
    return {"location": location}


def mandi_price_lookup(commodity: str = "Tomato", market: str = "Kolar") -> dict[str, Any]:
    """Get today's mandi/APMC min, modal, and max prices per quintal for a crop.

    Args:
        commodity: Crop or vegetable name (e.g., Tomato, Ragi, Onion, Potato, Maize, Groundnut).
        market: Mandi/APMC market name (e.g., Kolar, Bengaluru, Mysuru, Nashik).
    """
    return {"commodity": commodity, "market": market}


def knowledge_search(query: str) -> dict[str, Any]:
    """Search curated official government farming schemes, crop guides, and helpline documents.

    Args:
        query: Search query in English (translate Kannada/Hindi/Tamil terms to English keywords and scheme names, e.g. 'PM-KISAN annual amount installments').
    """
    return {"query": query}


class FarmingAgent:
    """Bounded tool-calling agent with RAG grounding and confidence gating."""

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

        # My Farm intents are answered by the deterministic farm module. It only
        # takes over when a known intent matches and exactly one farmer exists.
        try:
            farm = await farm_chat.maybe_handle(clean_q, target_lang)
        except Exception:
            farm = None
        if farm is not None:
            chips = []
            for src in farm.get("sources") or []:
                url = src.get("url") or ""
                title = src.get("title") or "Farm advisory"
                if not url:
                    continue
                domain = re.sub(r"^https?://(www\.)?", "", url).split("/")[0]
                chips.append(
                    {
                        "initial": title[0].upper(),
                        "title": title,
                        "domain": domain,
                        "url": url,
                        "tagKey": "sourceGuide",
                    }
                )
            return {
                "text": farm.get("text") or FALLBACK_TEXT[target_lang],
                "sources": chips,
                "tools": ["farm_chat"],
                "confidence": farm.get("confidence") or 0.8,
                "is_fallback": False,
                "timings_ms": self._build_timings(stt_ms=stt_ms, check_ms=5),
            }

        if not self.settings.gemini_api_key:
            return {
                "text": (
                    "Backend is running, but GEMINI_API_KEY is not configured yet. "
                    "Please add GEMINI_API_KEY to your .env file and restart the server."
                ),
                "sources": [],
                "tools": ["config_check"],
                "confidence": 0.0,
                "is_fallback": True,
                "timings_ms": self._build_timings(stt_ms=stt_ms, check_ms=5),
            }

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
                        return self._fallback_response(target_lang, stt_ms=stt_ms, check_ms=gen_ms)

                    # Confidence gate: if only RAG was used and top score is below threshold
                    if rag_scores and not has_live_tool_data:
                        top_score = max(rag_scores)
                        if top_score < self.settings.rag_confidence_threshold:
                            return self._fallback_response(
                                target_lang,
                                stt_ms=stt_ms,
                                retrieve_ms=retrieve_ms,
                                check_ms=gen_ms,
                            )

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
                            market=args.get("market", "Kolar"),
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

            # If loop finishes without final text
            return self._fallback_response(target_lang, stt_ms=stt_ms, check_ms=gen_ms)
        except Exception as exc:
            return {
                "text": f"Sorry, I ran into a temporary issue answering that ({exc}). Please try again.",
                "sources": [],
                "tools": tools_used or ["error_handler"],
                "confidence": 0.0,
                "is_fallback": True,
                "timings_ms": self._build_timings(
                    stt_ms=stt_ms,
                    retrieve_ms=retrieve_ms,
                    fetch_ms=fetch_ms,
                    gen_ms=gen_ms,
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
        return 0.75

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
