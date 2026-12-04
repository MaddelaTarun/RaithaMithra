# RaithaMithra — Voice-First Farming Assistant

**Latest Update**: Code review and security improvements implemented

A comprehensive, multilingual AI-powered farming assistant that provides weather forecasts, government scheme information, mandi prices, and personalized crop management through voice and text interfaces.

> ⚠️ **Recent Changes**: Security hardening, input validation, logging, and CORS restrictions added. See [CODE_REVIEW.md](CODE_REVIEW.md) for details.

## Run it

Open `index.html` directly, or serve the folder:

```bash
python -m http.server 4173
```

Then visit `http://localhost:4173`.

Use `localhost` or HTTPS for browser microphone access. If the mic is unavailable or blocked, the UI automatically uses a demo question so the flow never dead-ends. Answers are spoken with the browser's `speechSynthesis` at `0.9` rate.

## What is included

- **Voice console** — large mic, listening state with timer and waveform, live transcript via Web Speech API, text fallback in the composer.
- **My Farm reminders** — say “I want to grow potato on 2 acres in Kolar” and get a small step-by-step plan. One large task card at a time, with Done, Later and Hear buttons. When you mark sowing done, the plan switches to growing and rebuilds watering and spraying from that real date. Watering and spraying tasks move automatically when rain or strong wind is forecast.
- **Grounded answer cards** — confidence badge, source cards with official links, tool chips, and a per-stage latency panel.
- **Three core flows + safe fallback** — weather and spraying advice, PM-KISAN scheme amount, Kolar tomato mandi price, and an out-of-scope response.
- **Four languages** — English, Kannada, Hindi and Tamil, including UI copy, demo questions, answers and speech locale.
- **Light and dark themes** — red / black / white palette with warm neutrals, persisted in `localStorage`.
- **Accessibility** — large tap targets, keyboard focus states, reduced-motion support, skip link, ARIA labels and live conversation updates.
- **Responsive layout** — desktop sidebar and context rail collapse into a single-column mobile view with a sticky composer.
- **Context rail** — demo weather snapshot, sample mandi prices, PM-KISAN spotlight, and Kisan Call Centre helpline.

## Files

```text
index.html            app shell, icons, static content
assets/styles.css     design tokens, layout, themes, responsive rules
assets/app.js         i18n, demo answer engine, voice I/O, interactions
PRD.md                product requirements
```

## Demo path

1. Tap the mic and allow the browser microphone, or pick a demo question from the sidebar.
2. Try the weather, scheme and price questions.
3. Open **My Farm**, tap the big mic and describe your crop. Finish the first task with **Done**, or use **Later** to hear about it tomorrow.
4. Ask “Should I water my potato plant?” to hear the weather-aware answer for your saved plot.
5. Try the cricket fallback to see the safe response and amber warning state.
6. Switch the language to Kannada/Hindi/Tamil and repeat.
7. Toggle light/dark mode, sound, and start a new conversation.

## Connecting the real backend

The UI currently uses a small deterministic answer engine in `assets/app.js` (`DEMOS`). Replace the `ask()` render path with a call to the PRD contract:

```js
answer(question, lang) -> { text, sources, tools, timings_ms }
```

The answer card, source cards and technical-details panel already accept that shape. Weather and mandi data shown in the rail are demo values; the mandi card is explicitly labelled **Sample**. No pesticide dosage advice is given; the Kisan Call Centre number is present in the sidebar, the rail and the composer disclaimer.

Only theme, language and sound preferences are stored locally. My Farm also stores a random device id so the server can find your plot; no name, phone number or other personal data is collected.


## Running the Backend

1. Copy `.env.example` to `.env` and add your `GEMINI_API_KEY` (required for Gemini LLM, Embeddings, and Gemini Audio STT). Optionally add `GROQ_API_KEY` for faster Whisper STT and `DATA_GOV_API_KEY` for live Agmarknet mandi prices.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the FastAPI server (which also serves the web UI at `http://127.0.0.1:8000`):

```bash
python -m uvicorn backend.main:app --reload
```

4. Run the test suite:

```bash
python -m pytest -v
```

## 🛡️ Security Configuration

### Required for Production

1. **Configure CORS origins** in `.env`:
   ```env
   ALLOWED_ORIGINS=http://localhost:8000,https://yourdomain.com
   ```

2. **Never commit** `.env` file or any files containing API keys

3. **Use environment-specific configs**:
   ```env
   # Production
   ALLOWED_ORIGINS=https://yourdomain.com
   GEMINI_FALLBACK_MODELS=gemini-1.5-flash,gemini-1.5-pro
   ```

4. **Enable HTTPS** in production (required for browser microphone)

### Input Validation

All API endpoints now validate:
- ✅ Question length (1-1000 chars)
- ✅ Language codes (en, hi, kn, ta only)
- ✅ farmer_id format (alphanumeric, dash, underscore)
- ✅ Request sanitization

### Request Logging

All requests are logged with timing information:
```
2024-12-04 05:30:15 - INFO - POST /api/ask status=200 duration=2341.52ms
```

Check logs for debugging and monitoring.

## 📋 Code Quality

### Recent Improvements (v1.0)

✅ **Security**: CORS whitelist, input validation, SQL injection prevention  
✅ **Logging**: Structured request/response logging with timings  
✅ **Configuration**: Added `GEMINI_FALLBACK_MODELS` and `ALLOWED_ORIGINS`  
✅ **Dependencies**: Added slowapi for rate limiting  
✅ **.gitignore**: Enhanced to prevent database file leaks  

See [CODE_REVIEW.md](CODE_REVIEW.md) for full details of 32 issues reviewed and top 10 fixes implemented.
