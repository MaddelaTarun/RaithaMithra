# Product Requirements Document (PRD)

## 1. Project Summary

**Project:** Multilingual Voice Assistant for Farmers  
**Type:** 24-hour hackathon MVP  
**Platform:** OpenCode / Web demo (Streamlit or lightweight web UI), with IVR-ready backend  
**Target users:** Rural farmers, including low-literacy users, who prefer voice over text  
**Primary demo language:** Kannada, Hindi, or Tamil (pick one for MVP; add second as stretch)

### One-liner
A voice-first farming assistant where a farmer asks a question aloud in a regional language and gets a short, spoken, grounded answer about weather, government schemes, or mandi prices.

### Problem
Farmers need timely information on weather, schemes, and crop prices, but most existing apps are text-heavy, English-heavy, or hard to navigate. This creates barriers for low-literacy and rural users who need fast, trustworthy answers in their own language.

### Goal
Build a demo-ready MVP in 24 hours that proves:
1. Farmers can ask by voice and understand the spoken answer.
2. Answers are grounded in curated sources, not hallucinated.
3. Live weather and sample/live mandi data can be retrieved reliably.
4. Out-of-scope questions fail gracefully and safely.

---

## 2. Reference Project Analysis

Three similar projects were reviewed.

| Project | What it has | Fit | License / caution | What to reuse |
|---|---|---:|---|---|
| [kisan-mitra-voice-agent](https://github.com/MANOJ21K/kisan-mitra-voice-agent) | Sarvam STT→LLM tool-calling→TTS, live weather, Agmarknet mandi, tests/eval, Streamlit | ~90% | MIT | Tool registry, bounded agent loop, per-stage latency, error-as-data pattern, golden eval idea |
| [Raitha-Sathi](https://github.com/SiriKorti/Raitha-Sathi-Conversational-Chatbot-for-farmers) | FAISS RAG, Kannada crop Q&A datasets, context builder, FastAPI, voice routes | ~70% | **No visible license found** | RAG architecture pattern only; do not copy datasets/code without permission |
| [kisanvaani](https://github.com/teknikality/kisanvaani) | WhatsApp voice assistant, Google STT/TTS, intent routing, mandi/weather, spoken prompt discipline | ~65% | MIT | 2-sentence spoken prompt rules, 0.9 speaking rate, telephony audio profile, WhatsApp webhook pattern |

### Recommendation
**Start from `kisan-mitra`'s engineering skeleton, add real RAG with citations, and borrow spoken-output discipline from `kisanvaani`.** Do not depend on `Raitha-Sathi` assets directly because license is unclear.

---

## 3. MVP Scope

### In scope (24-hour MVP)
- Voice question in **one regional language**.
- Spoken answer in the same language.
- RAG over curated farming guides and government-scheme documents.
- Source shown in UI and mentioned briefly in speech.
- Live weather lookup.
- Sample mandi-price lookup, with optional live Agmarknet fallback.
- Graceful fallback for out-of-scope or low-confidence questions.
- Demo script: 3 spoken questions — weather, scheme, price.

### Out of scope (for 24 hours)
- Full WhatsApp production integration.
- Real outbound calling/SMS campaigns.
- User accounts, farm diary, complex profiles.
- Large multilingual corpus.
- Pesticide dosage recommendation without safety review.
- Real phone-number IVR unless KYC/number already provisioned.

### Stretch goals
- Second language.
- WhatsApp-style interface or actual WhatsApp webhook.
- IVR-style menu: "Press 1 for weather, 2 for schemes, 3 for prices, or speak your question."
- Reminders for sowing/spraying windows (UI cards only).

---

## 4. Users and Use Cases

### Primary user
- **Farmer / rural cultivator**: may have low literacy, limited English, intermittent connectivity, uses mobile phone as primary device.

### Core use cases

| ID | Use case | Example question | Expected answer |
|---|---|---|---|
| UC1 | Weather + action | "Kolar mein aaj spray kar sakta hoon?" | 3-day weather summary + spray/irrigate advice + source/tool result |
| UC2 | Scheme information | "PM Kisan mein kitne paise milte hain?" | Amount, eligibility/installment summary, official source |
| UC3 | Mandi price | "Aaj tomato ka mandi bhav kya hai?" | Min/modal/max price, market, date/source; sample/live note |
| UC4 | Out of scope | "Kal cricket match kaun jeeta?" | Polite fallback: only weather/schemes/prices supported |

---

## 5. Functional Requirements

### FR1 — Voice Input
- User can record audio from browser UI.
- System transcribes speech using STT (Sarvam Saaras / Bhashini / Whisper/Web Speech fallback).
- System detects or is configured for selected demo language.

**Acceptance:** Speaking a demo question produces a readable transcript within the UI.

### FR2 — Spoken Output
- System converts answer text to speech in the same language.
- Audio is short, clear, and playable in browser.
- Speaking rate target: ~0.9 for clarity.

**Acceptance:** Every demo answer is spoken back automatically or via play button.

### FR3 — Grounded RAG
- Curated corpus of 10–15 public documents (schemes + crop guides + helpline/safety).
- Each chunk stores: `doc_id, title, url, last_updated, text`.
- Retriever returns top chunks with scores.
- Low-confidence retrieval triggers fallback; no free-form hallucinated scheme/price facts.

**Acceptance:** Scheme answers include visible source card and spoken source tag.

### FR4 — Live Weather
- Weather tool fetches 3-day forecast by location.
- Tool derives simple farming advice (e.g., delay spraying if rain >= threshold).
- Failure returns `{"error": ...}` and assistant relays it plainly.

**Acceptance:** Weather question returns location, forecast summary, and spray advice.

### FR5 — Mandi Price
- Default: sample mandi JSON for reliable demo.
- Optional: live data.gov.in Agmarknet lookup when API key/network available.
- Failure falls back to sample or clear unavailable message.

**Acceptance:** Price question returns commodity, market, min/modal/max, unit, and date/source note.

### FR6 — Graceful Fallback
- Out-of-scope questions get a fixed polite response in the selected language.
- Missing data is stated honestly.
- No invented prices, dates, scheme amounts, or citations.

**Acceptance:** "Cricket" or unknown commodity produces safe fallback, no hallucinated facts.

### FR7 — Demo UI
- Big mic button, transcript, answer text, audio playback, source cards, tool/latency debug panel.
- Optional big buttons for Weather / Scheme / Price.

**Acceptance:** A judge can complete 3-question demo without reading code.

---

## 6. Non-Functional Requirements

| Category | Requirement | Target |
|---|---|---|
| Accessibility | Voice-first, minimal text, large controls, high contrast | Demo usable on laptop/phone browser |
| Latency | Show per-stage timing | p95 < ~10s in demo conditions |
| Reliability | No crash on empty audio, tool failure, bad query | 100% graceful handling in golden set |
| Grounding | Scheme/crop answers must cite source | 100% of scheme answers show source |
| Safety | No dangerous agronomy dosage; include helpline | Helpline visible/spoken where relevant |
| Privacy | No PII stored beyond session; no call recording by default | Session-only demo data |
| Licensing | Use MIT/permissive deps and original/public-domain content | No unlicensed dataset copying |

---

## 7. Proposed Architecture

```text
[Farmer voice/text]
        |
        v
[UI: Streamlit/Web]  --(audio)--> [STT: Sarvam/Bhashini]
        |                               |
        |<---------- transcript --------|
        v
[Agent / Router]
   |        |        |
   |        |        +--> [Weather Tool: Open-Meteo]
   |        +-----------> [Mandi Tool: Agmarknet/sample JSON]
   +--------------------> [RAG: curated docs -> retrieve -> context]
                                   |
                                   v
                             [LLM answer generation]
                                   |
                                   v
                     [Grounded answer + sources + confidence gate]
                                   |
                                   v
                        [TTS: Sarvam/Bulbul/gTTS]
                                   |
                                   v
                     [Spoken answer + source card + debug timings]
```

### Key design decisions
- **Single backend contract:** `answer(question, lang) -> {text, sources, tools, timings_ms}` so web, WhatsApp, and IVR can reuse it.
- **Tools never raise:** return `{"error": ...}`.
- **Confidence gate:** if retrieval score < threshold, answer fallback instead of guessing.
- **Sample-first mandi:** avoid demo failure due to external API/rate limit.
- **Spoken output rules:** 2–3 short sentences, no markdown, no bullets, same language, source mention.

---

## 8. Data & Integrations

### Curated corpus (MVP)
Create 10–15 small docs from public sources:

| Doc | Suggested source |
|---|---|
| PM-KISAN | https://pmkisan.gov.in/ |
| PMFBY crop insurance | https://pmfby.gov.in/ |
| Kisan Credit Card | https://www.myscheme.gov.in/schemes/kcc / NABARD |
| Soil Health Card | https://soilhealth.dac.gov.in/ |
| Karnataka Raitha schemes / RSK | https://raitamitra.karnataka.gov.in/ or official state portal |
| Weather advisory practice | IMD / local agromet bulletin |
| 4–6 crop guides | ICAR/University extension publications |
| Safety/helpline | Kisan Call Centre 1800-180-1551 |

### External APIs
- **STT/TTS/LLM:** Sarvam AI (preferred for Indian languages).
- **Weather:** Open-Meteo geocoding + forecast (no key).
- **Mandi:** data.gov.in Agmarknet (optional key) + local sample JSON fallback.

### IVR / Phone integration (stretch)
- **Best production path:** Exotel Voice API + AgentStream for real-time audio.
- **Alternative:** Twilio Voice webhook; but India domestic calling has regulatory/KYC constraints.
- **Hackathon-safe demo:** simulate IVR in web UI with DTMF-style buttons and voice input; document real telephony adapter.

---

## 9. 24-Hour Plan & Team Split

### Team
- **M1 — Voice & UX:** Streamlit UI, mic/audio playback, TTS settings, backup audio.
- **M2 — RAG & Grounding:** corpus, chunking, retrieval, citations, confidence gate.
- **M3 — Agent & Tools:** tool-calling, weather, mandi, scheme lookup, fallback.
- **M4 — QA, Deploy, Demo:** golden set, tests, deploy, README, pitch/demo.

### Timeline

| Time | Milestone | Owner | Done when |
|---|---|---|---|
| H0–H1 | Freeze contract | All | `CONTRACT.md`, demo language, 3 questions, fallback text agreed |
| H1–H3 | Foundations | M1-M4 | voice roundtrip, 12 docs, weather+sample mandi, golden set skeleton |
| H3–H7 | Core intelligence | M1-M3 | scheme question returns grounded answer with source; cricket returns fallback |
| H7 | Integration checkpoint | All | one spoken end-to-end demo works |
| H7–H11 | Live data + hardening | All | weather spray advice, mandi fallback, eval runner, deploy |
| H11–H15 | Accessibility polish | All | empty audio handled, repeat button, source cards, second language optional |
| H15 | Stretch gate | All | if 3 demos pass, add IVR-style UI or second language; else bugfix only |
| H15–H19 | Stretch / bugfix | Split | IVR simulation or WhatsApp design; reminders cards |
| H19–H24 | Freeze & rehearse | All | tests pass, demo rehearsed 5x, backup audio/video ready |

---

## 10. Success Metrics

### Demo metrics
- **3/3 demo questions** answered correctly in spoken form.
- **100%** scheme answers include at least one source.
- **100%** out-of-scope golden cases return safe fallback.
- **>=10/12** golden set cases pass.
- **p95 latency** under ~10 seconds in demo environment.

### Qualitative jury metrics
- **Speech accuracy:** transcript understandable in regional language.
- **Answer grounding:** user can see where answer came from.
- **Accessibility:** low-literacy user can operate with mic and big buttons.

---

## 11. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| STT/TTS API slow or rate-limited | Demo fails live | Pre-record backup audio, cache 3 answers, keep text fallback |
| Live mandi API unavailable | Missing price answer | Sample JSON fallback; show "sample data" label clearly |
| RAG hallucination / wrong scheme | Loss of trust, jury penalty | Low-confidence gate, strict prompt, citations required |
| Unlicensed code/data reuse | Legal/ethical issue | Use MIT repos for patterns only; create own corpus from public sources |
| IVR telephony provisioning delays | Stretch feature blocks team | Simulate IVR in web UI; keep telephony adapter as documented next step |
| Noisy audio / empty mic input | Poor UX | Retry prompt, VAD/empty-audio check, text input fallback |
| Unsafe agronomy advice | Harmful recommendation | No dosage advice; general guidance only + helpline disclaimer |

---

## 12. Demo Script (Judge Flow)

1. **Weather:** Farmer asks in regional language: "Can I spray today in Kolar?"  
   Assistant speaks: short forecast + rain/spray advice + source.
2. **Scheme:** "How much money do I get in PM-Kisan and how?"  
   Assistant speaks: ₹6,000/year, 3 installments, official source.
3. **Price:** "What is today's tomato price in Kolar mandi?"  
   Assistant speaks: min/modal/max, market, sample/live note.
4. **Fallback (optional):** "Who won the cricket match?"  
   Assistant speaks: polite out-of-scope response.

---

## 13. Deliverables

- Working web demo with voice input/output.
- Curated grounded corpus with source metadata.
- Golden eval set and test report.
- Deployed URL or local run instructions.
- README + architecture diagram.
- 2-minute demo video / backup audio.
- PRD (this document).

---

## 14. Recommended Immediate Next Step

1. Create `agri-voice-mvp/` starter (already scaffolded in workspace if present).
2. Add `.env` with `SARVAM_API_KEY`.
3. Run `streamlit run streamlit_app.py`.
4. Confirm one spoken question works end-to-end.
5. Replace seed scheme data with 12 curated docs + retrieval.

**MVP rule:** ship the grounded 3-question demo first; add IVR/WhatsApp only after the hour-15 gate passes.
