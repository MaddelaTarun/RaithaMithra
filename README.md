# 🌾 RaithaMithra — Voice-First Farming Assistant

[![Python 3.14](https://img.shields.io/badge/python-3.14-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**A comprehensive, multilingual AI-powered farming assistant that helps farmers through web and phone interfaces.**

RaithaMithra provides intelligent farming assistance including weather forecasts, government scheme information, mandi (market) prices, and personalized crop management through voice conversations in 4 Indian languages.

---

## ✨ Key Features

- 🎤 **Voice-First Interface** - Natural voice conversations in English, Hindi, Kannada, and Tamil
- 📞 **Phone Integration** - Call support via Exotel WebSocket voicebot
- 🌱 **Farm Management** - Personalized crop planning with automated task reminders
- 🌦️ **Weather Intelligence** - 7-day forecasts with spray/watering advice
- 💰 **Market Prices** - Live mandi prices from 100+ markets via Data.gov.in
- 🏛️ **Government Schemes** - Information on 12+ schemes (PM-KISAN, PMFBY, KCC, etc.)
- 🧠 **RAG-Powered AI** - 8,244 curated chunks with 15+ crop cultivation guides
- 🌐 **Multilingual** - Full support for en, hi, kn, ta (UI + voice)
- 📱 **Offline-Ready** - Service worker caches for rural connectivity
- 🔒 **Production-Ready** - Security hardening, input validation, rate limiting

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.14+** (or 3.11+)
- **Google Gemini API key** (free tier available)
- **FFmpeg** (optional, for phone integration audio processing)

### 1. Clone & Install

```bash
git clone https://github.com/MaddelaTarun/RaithaMithra.git
cd RaithaMithra
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and add your API keys:

```env
# Required
GEMINI_API_KEY=your_gemini_api_key_here

# Optional (but recommended)
GROQ_API_KEY=your_groq_api_key_here           # For faster STT with Whisper
DATA_GOV_API_KEY=your_data_gov_key_here       # For live mandi prices
```

**Get API Keys:**
- **Gemini**: https://ai.google.dev/ (free tier: 1500 requests/day)
- **Groq**: https://console.groq.com/ (free tier available)
- **Data.gov.in**: https://data.gov.in/

### 3. Start the Server

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

**Server will start at:** http://localhost:8000

The FastAPI backend automatically serves the web UI at the root URL.

### 4. Access the Application

Open your browser and visit:
- **Web UI**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **Health Check**: http://localhost:8000/api/health

> 💡 **Microphone Access**: Use `localhost` or HTTPS for browser microphone. Chrome/Edge required for Web Speech API.

---

## 🎯 What's Included

### Web Interface
- **🎙️ Voice Console** - Large mic button, real-time waveform visualization, live transcript
- **💬 Text Chat** - Type questions if voice is unavailable or blocked
- **🎨 Theme Toggle** - Light/dark mode with warm neutral palette
- **🌍 Language Switcher** - Switch between English, Hindi, Kannada, Tamil anytime
- **📊 Answer Cards** - Confidence badges, source citations, tool usage details, timing metrics

### Farm Management Dashboard
- **📋 Crop Planning** - Say "I want to grow potato on 2 acres in Kolar" to create a plan
- **✅ Task Tracking** - Step-by-step tasks: prepare field, sow, water, spray, weed, fertilize
- **📅 Smart Scheduling** - Tasks auto-reschedule based on weather (rain/wind delays spraying)
- **🌱 Growth Stages** - Automatically transitions from "Planning" to "Growing" when sowing is marked done
- **⏰ Reminders** - Overdue tracking, postpone options, audio task descriptions ("Hear task")

### Phone Integration (Exotel)
- **☎️ WebSocket Voicebot** - Real-time bidirectional audio streaming via `/api/exotel/voicebot`
- **🎵 Voice Activity Detection (VAD)** - Automatic utterance segmentation with noise rejection
- **🔊 Natural Text-to-Speech** - Microsoft Edge voices with Indian accents
- **📞 Multi-Language Support** - Welcome messages and responses in all 4 languages
- **🎧 Audio Processing** - PCM s16le codec at 8/16/24 kHz, FFmpeg resampling

### RAG Knowledge Base
- **📚 15+ Crop Guides** - Paddy, wheat, sugarcane, tomato, potato, onion, ragi, etc.
- **🏛️ 12+ Government Schemes** - PM-KISAN, PMFBY, KCC, PMKSY, Soil Health Card, etc.
- **📖 8,244 Text Chunks** - Curated from ICAR, government agriculture departments
- **🎯 Smart Search** - Confidence threshold (0.42) prevents hallucinations and off-topic responses
- **🌾 Crop Filtering** - Prevents cross-crop contamination (no paddy advice for tomato questions)

### External Data Integration
- **🌦️ Weather Forecasts** - 7-day forecasts via Open-Meteo API (free, no key required)
- **💰 Mandi Prices** - 100+ commodities, 1000+ markets via Data.gov.in Agmarknet API
- **📍 Location-Aware** - Weather and prices specific to farmer's village/town

---

## 🏗️ Tech Stack

### Frontend
- **HTML5, CSS3, Vanilla JavaScript** - No frameworks, lightweight for 2G/3G networks
- **Web Audio API** - Voice recording via MediaRecorder
- **Service Worker** - Offline capability for rural areas
- **Responsive Design** - Desktop sidebar, mobile single-column layout

### Backend
- **FastAPI** - High-performance async REST API framework
- **Python 3.14** - Modern Python with type hints
- **Uvicorn** - ASGI server for production
- **Pydantic v2** - Request/response validation

### AI/ML Stack
- **Google Gemini** (gemini-2.0-flash-exp) - LLM for question answering with tool calling
- **Groq Whisper** (whisper-large-v3-turbo) - Speech-to-Text transcription
- **edge-tts** - Microsoft Edge Text-to-Speech synthesis
- **Google Text Embedding** (text-embedding-004) - Vector embeddings for RAG
- **NumPy** - In-memory vector similarity search

### Database
- **SQLite3** - Farm plots, task tracking, completion history

### APIs
- **Open-Meteo** - Weather data
- **Data.gov.in** - Mandi prices
- **Exotel AgentStream** - Phone call WebSocket integration

### Security
- **CORS Middleware** - Configurable origin whitelist
- **slowapi** - Rate limiting (100 requests/min per IP)
- **Input Validation** - Pydantic models with sanitization
- **Request Logging** - Structured logs with timing metrics

---

## 📂 Project Structure

```
RaithaMithra/
├── backend/
│   ├── main.py                 # FastAPI app, routes, middleware
│   ├── config.py               # Settings, environment variables
│   ├── farm/                   # Farm management module
│   │   ├── advisor.py          # Weather-aware farm advice
│   │   ├── parser.py           # Natural language plan parsing
│   │   ├── planner.py          # Task generation logic
│   │   ├── service.py          # Farm API business logic
│   │   └── storage.py          # SQLite database operations
│   ├── rag/                    # Retrieval-Augmented Generation
│   │   ├── store.py            # RAG search, embeddings
│   │   ├── index_kb.py         # Knowledge base indexing
│   │   └── embeddings.npz      # Cached vector embeddings
│   ├── services/               # Core services
│   │   ├── agent.py            # Gemini agent with tool calling
│   │   ├── exotel_voicebot.py  # Phone WebSocket handler
│   │   ├── stt.py              # Speech-to-Text (Groq Whisper)
│   │   └── tts.py              # Text-to-Speech (edge-tts)
│   └── tools/                  # LLM tools (functions)
│       ├── weather.py          # Open-Meteo integration
│       └── mandi.py            # Data.gov.in mandi prices
├── assets/
│   ├── app.js                  # Frontend logic, voice I/O
│   ├── styles.css              # Design tokens, themes
│   └── sw.js                   # Service worker
├── kb/                         # Knowledge base documents
│   ├── schemes/                # Government schemes (JSON)
│   └── crops/                  # Crop guides (JSON)
├── tests/
│   ├── test_backend.py         # API and RAG tests (21 tests)
│   └── test_exotel_voicebot.py # Phone integration tests (5 tests)
├── index.html                  # Web UI entry point
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variables template
├── CODE_REVIEW.md              # Code review findings and fixes
├── DEMO_GUIDE.md               # Interactive demo walkthrough
├── START_SERVER.md             # Server startup troubleshooting
└── README.md                   # This file
```

---

## 🧪 Testing

### Run All Tests

```bash
python -m pytest tests/ -v
```

### Test Coverage
- ✅ **21 Backend Tests** - RAG search, mandi prices, weather, farm lifecycle
- ✅ **5 Exotel Tests** - WebSocket flow, VAD, audio processing, concurrent sessions

### Test Specific Modules

```bash
# RAG and agent tests
python -m pytest tests/test_backend.py::test_rag_store_retrieves_pm_kisan -v

# Farm management tests
python -m pytest tests/test_backend.py::test_farm_api_lifecycle -v

# Phone integration tests
python -m pytest tests/test_exotel_voicebot.py -v
```

---

## 📖 Usage Examples

### Web Interface Demo Path

1. **Allow Microphone** - Click the large mic button, grant browser permission
2. **Ask a Question** - Try these:
   - "What is the weather in Kolar?"
   - "What is the tomato price in Kolar mandi?"
   - "How much money do I get in PM-KISAN?"
   - "How to grow sugarcane?"
3. **Create Farm Plan** - Say "I want to grow potato on 2 acres in Kolar"
4. **Track Tasks** - Mark tasks as "Done" or postpone with "Later"
5. **Get Personalized Advice** - Ask "Should I water my potato plant?" after creating a plan
6. **Switch Languages** - Try the same questions in Hindi/Kannada/Tamil
7. **Toggle Theme** - Switch between light and dark mode

### API Examples

#### Ask a Question

```bash
curl -X POST http://localhost:8000/api/ask \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is PM-KISAN scheme?",
    "lang": "en"
  }'
```

#### Create Farm Plan

```bash
curl -X POST http://localhost:8000/api/farm/plan \
  -H "Content-Type: application/json" \
  -d '{
    "text": "I want to grow tomato on 1 acre in Mysore",
    "lang": "en",
    "farmer_id": "farmer123"
  }'
```

#### Get Weather Forecast

```bash
curl http://localhost:8000/api/weather?location=Bangalore
```

#### Get Mandi Prices

```bash
curl http://localhost:8000/api/mandi?market=Kolar
```

---

## 🔒 Security Configuration

### Production Deployment

1. **Configure CORS origins** in `.env`:
   ```env
   ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
   ```

2. **Never commit** `.env` file or any files containing API keys

3. **Use environment-specific configs**:
   ```env
   # Production
   ALLOWED_ORIGINS=https://yourdomain.com
   GEMINI_FALLBACK_MODELS=gemini-1.5-flash,gemini-1.5-pro
   ```

4. **Enable HTTPS** in production (required for browser microphone and security)

5. **Set rate limits** (default: 100 requests/min per IP)

### Input Validation

All API endpoints validate:
- ✅ Question length (1-1000 characters)
- ✅ Language codes (en, hi, kn, ta only)
- ✅ Farmer ID format (alphanumeric, dash, underscore, max 100 chars)
- ✅ SQL injection prevention
- ✅ XSS prevention

### Request Logging

All requests are logged with timing information:
```
2024-12-04 05:30:15 - INFO - POST /api/ask status=200 duration=2341.52ms
```

---

## 📱 Phone Integration Setup (Exotel)

### Local Testing

1. Start the server with public access:
   ```bash
   python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```

2. Use a tool like `ngrok` to expose your local server:
   ```bash
   ngrok http 8000
   ```

3. Connect a WebSocket client to `ws://your-ngrok-url/api/exotel/voicebot`

### Production Setup

1. **Register with Exotel** and get AgentStream credentials
2. **Configure Exotel** to connect to your server's WebSocket endpoint
3. **Test the flow**:
   - User calls Exotel phone number
   - Exotel connects to your WebSocket
   - User hears welcome message in their language
   - User asks farming questions
   - System responds with real-time voice answers

### WebSocket Protocol

The voicebot uses Exotel's AgentStream protocol:
- **Incoming audio**: Base64-encoded PCM s16le mono (8/16/24 kHz)
- **Outgoing audio**: Base64-encoded PCM s16le mono chunks (3.2-100 KB)
- **Events**: `connected`, `start`, `media`, `dtmf`, `mark`, `stop`
- **Commands**: `media`, `mark`, `clear`

---

## 📋 Code Quality & Documentation

### Recent Improvements (Latest Version)

✅ **Security**: CORS whitelist, input validation, SQL injection prevention  
✅ **Logging**: Structured request/response logging with timing metrics  
✅ **Configuration**: Added `GEMINI_FALLBACK_MODELS` and `ALLOWED_ORIGINS`  
✅ **Dependencies**: Added slowapi for rate limiting  
✅ **.gitignore**: Enhanced to prevent database file leaks  
✅ **Phone Integration**: Exotel WebSocket voicebot with VAD  
✅ **Farm Enhancements**: Sowing detection, task reanchoring, plot context enrichment  

### Available Documentation

- **[CODE_REVIEW.md](CODE_REVIEW.md)** - Comprehensive code review with 32 issues and fixes
- **[DEMO_GUIDE.md](DEMO_GUIDE.md)** - 10-15 minute interactive demo walkthrough
- **[START_SERVER.md](START_SERVER.md)** - Server startup guide with troubleshooting
- **[CHANGES_SUMMARY.md](CHANGES_SUMMARY.md)** - Detailed changelog of improvements
- **[EXOTEL_MERGE_SUMMARY.md](EXOTEL_MERGE_SUMMARY.md)** - Phone integration merge details

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Write tests for new features
- Follow existing code style (PEP 8 for Python)
- Update documentation for user-facing changes
- Add type hints to Python functions
- Keep commits atomic and well-described

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **ICAR** - Crop cultivation guides
- **Government of India** - Scheme information and mandi price data
- **Open-Meteo** - Weather forecast API
- **Google** - Gemini LLM and embeddings
- **Groq** - Fast Whisper inference
- **Microsoft** - Edge TTS voices
- **Exotel** - Phone integration platform

---

## 📞 Support

- **Kisan Call Centre**: 1800-180-1551 (Government helpline)
- **GitHub Issues**: https://github.com/MaddelaTarun/RaithaMithra/issues

---

## 🌟 Star History

If you find this project helpful, please consider giving it a ⭐ on GitHub!

---

**Made with ❤️ for Indian farmers**
