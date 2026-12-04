# RaithaMithra - Complete Demo Guide

**🎯 Purpose**: Show off all features of RaithaMithra to stakeholders, investors, or users

**⏱️ Duration**: 10-15 minutes for full demo

---

## 🚀 Before You Start

### Pre-Demo Checklist

```powershell
# 1. Make sure server is running
python -m uvicorn backend.main:app --reload --port 8001

# 2. Check health (should return "ok": true)
curl http://127.0.0.1:8001/api/health

# 3. Open browser
start http://127.0.0.1:8001

# 4. Close any error notifications
# 5. Have these ready: microphone working, stable internet
```

**✅ You should see**:
- Clean chat interface
- "RaithaMithra" branding with sprout icon
- Language selector (top-right)
- Microphone button in composer (bottom)
- "My Farm" button (top-right)

---

## 📋 Demo Script (10 Minutes)

### Act 1: Introduction & Voice Chat (3 min)

#### 1.1 Introduce the Platform

**Say:**
> "RaithaMithra is a voice-first AI farming assistant designed for Indian farmers. It provides weather forecasts, government scheme information, mandi prices, and personalized crop management—all in their local language."

**Show:**
- Point to clean, minimalist interface
- Point to language selector: English, ಕನ್ನಡ, हिन्दी, தமிழ்
- Point to voice button (microphone icon)

---

#### 1.2 Demo Voice Input (English)

**Do:**
1. Click the **microphone button** (in composer at bottom)
2. When it shows "Listening...", ask:
   ```
   "What's the weather in Kolar?"
   ```
3. Wait 2 seconds of silence (auto-submits)

**Expected:**
- Mic button changes to stop icon during recording
- Live transcription appears below composer
- After ~3-5 seconds, AI response appears with:
  - **Grounded answer badge** (green)
  - 7-day weather forecast
  - Spraying advice (if rain expected)
  - **Source**: "Open-Meteo" link
  - **Voice playback** (auto-plays answer)

**Highlight:**
- "Notice the voice was transcribed in real-time"
- "The answer includes source citations"
- "Spraying advice is weather-aware"
- "Response is spoken aloud automatically"

---

#### 1.3 Demo Text Input (Fallback)

**Do:**
1. Type in the input box:
   ```
   What is PM-KISAN scheme?
   ```
2. Press **Enter**

**Expected:**
- Response appears with:
  - Scheme explanation
  - Eligibility criteria
  - Amount details (₹6,000/year)
  - **Source chips**: Official government PDFs
  - Confidence badge: "Grounded answer"

**Highlight:**
- "Text input works as backup if voice isn't available"
- "Notice the official PDF sources cited"
- "Information comes from our RAG knowledge base with 94 official documents"

---

### Act 2: Multilingual Support (2 min)

#### 2.1 Switch to Kannada

**Do:**
1. Click **language dropdown** (top-right)
2. Select **ಕನ್ನಡ (Kannada)**

**Show:**
- Entire UI translates instantly
- Hero text changes to Kannada
- All buttons and labels in Kannada
- Language indicator updates

**Say:**
> "The entire interface adapts to the farmer's language. UI text, voice input, and voice output all switch seamlessly."

---

#### 2.2 Ask Question in Kannada

**Do:**
1. Click **microphone button**
2. Ask (or use Google Translate to get phonetic):
   ```
   "ಬೆಂಗಳೂರು ಮಂಡಿಯಲ್ಲಿ ಟೊಮೆಟೊ ಬೆಲೆ ಎಷ್ಟು?"
   (What is tomato price in Bangalore mandi?)
   ```

**Expected:**
- Transcription in Kannada script
- Answer in Kannada with:
  - Current mandi price
  - Price trend (up/down)
  - Market location
  - **Voice output in Kannada** (edge-tts Indian voice)

**Highlight:**
- "Voice recognition works in multiple Indian languages"
- "Answers are spoken in natural Kannada voice"
- "Mandi prices are fetched live from APIs"

---

#### 2.3 Quick Language Tour

**Do:**
- Switch to **हिन्दी (Hindi)** - show UI changes
- Switch to **தமிழ் (Tamil)** - show UI changes
- Switch back to **English**

**Say:**
> "We support 4 major Indian languages with full voice and text support in each."

---

### Act 3: AI Agent Intelligence (2 min)

#### 3.1 Weather-Aware Spraying Advice

**Do:**
Type or ask:
```
"Should I spray pesticide today in Mysore?"
```

**Expected:**
- AI analyzes 7-day forecast
- Checks rain probability and wind
- Gives specific recommendation:
  - "Yes, safe to spray" OR
  - "Wait, rain expected in X hours"
  - "Best window: [specific time]"
- Shows confidence badge

**Highlight:**
- "AI doesn't just give weather—it gives actionable advice"
- "Considers rain timing, wind speed, and spray window"
- "Prevents wasted inputs and crop damage"

---

#### 3.2 Government Scheme Eligibility

**Do:**
Type or ask:
```
"Am I eligible for Kisan Credit Card?"
```

**Expected:**
- Lists eligibility criteria
- Explains documentation needed
- Mentions loan limits
- Provides application process
- Sources: Official KCC guidelines

**Highlight:**
- "Knowledge comes from 94 verified government PDFs"
- "Notice the source citations—all official documents"
- "AI summarizes complex schemes into simple answers"

---

#### 3.3 Out-of-Scope Handling (Safe Fallback)

**Do:**
Type or ask:
```
"Who won the cricket match yesterday?"
```

**Expected:**
- Yellow/amber badge: "Safe fallback"
- Polite response:
  - "I focus on farming guidance. For this question, try general search."
  - Or provides Kisan Call Centre number
- No fabricated answer

**Highlight:**
- "AI doesn't make up answers"
- "Gracefully handles out-of-scope questions"
- "Always directs to appropriate resources"

---

### Act 4: Farm Management Dashboard (3 min)

#### 4.1 Access My Farm

**Do:**
1. Click **"My Farm"** button (top-right, looks like sprout icon)
   OR click the farm icon in top bar
2. Farm sheet slides up from bottom

**Show:**
- Clean farm planning interface
- Voice input option (big mic button)
- Text input field
- Example prompt

---

#### 4.2 Create Crop Plan (Voice)

**Do:**
1. Click the **big microphone button** in center
2. Say:
   ```
   "I want to grow tomato on 2 acres in Kolar village"
   ```
3. Wait for processing

**Expected:**
- Transcription shows: "I want to grow tomato on 2 acres in Kolar village"
- Status: "Making your plan..."
- After ~3-5 seconds:
  - **Crop card** appears: "Growing: Tomato"
  - **Field size**: "2 acres"
  - **Location**: "Kolar"
  - **Upcoming tasks** list (4-6 tasks)
  - **Progress bar**: "0 of X tasks done"

**Highlight:**
- "Natural language input—no complex forms"
- "AI extracts crop, area, and location from speech"
- "Generates stage-based task plan automatically"

---

#### 4.3 Review Task Plan

**Show the task list:**

**Expected tasks:**
1. **Prepare the field** (Today/Due now)
   - "Clear the field and mix compost"
2. **Sow tomato** (In X days)
   - "Sow in morning with 30 cm between rows"
3. **Water tomato** (In X days)
   - "Water early morning or evening"
4. **Spray tomato** (In X days)
   - "Spray only early morning (6-9 AM)"
5. **Remove weeds** (In X days)
6. **Add fertilizer** (In X days)

**Highlight:**
- "Tasks are stage-aware and time-sequenced"
- "Each task has clear instructions"
- "Timing adapts to crop growth cycle"

---

#### 4.4 Complete a Task

**Do:**
1. Click **"Done"** button on first task ("Prepare the field")
2. Task is marked complete
3. Progress bar updates: "1 of 6 tasks done"
4. Next task becomes current

**Show:**
- Toast notification: "Good job!"
- Task moves to completed section
- Progress updates visually

**Highlight:**
- "Farmers track progress easily"
- "Voice feedback for completion"
- "Next task automatically highlighted"

---

#### 4.5 Hear Task Aloud

**Do:**
1. Click **"Hear task"** button (speaker icon)
2. Task is read aloud in selected language

**Expected:**
- Voice says: "Today: Sow tomato. Sow in the morning with 30 cm between rows."

**Highlight:**
- "Perfect for farmers who prefer listening"
- "Task descriptions are voice-optimized"
- "Works in all 4 languages"

---

#### 4.6 Change Crop Plan

**Do:**
1. Click **"Change crop"** button
2. Confirm dialog appears
3. Confirm change
4. Back to setup screen
5. Say: "I want to grow wheat on 5 acres in Bangalore"

**Expected:**
- Old plan replaced
- New plan generated for wheat
- Different task sequence (wheat lifecycle)
- Updated field size and location

**Highlight:**
- "Easy to start new crop cycles"
- "Each crop has unique task plan"
- "Knowledge base includes 10+ crops"

---

### Act 5: Advanced Features (2 min)

#### 5.1 Theme Switching

**Do:**
1. Click **moon icon** (top-right)
2. UI switches to dark mode
3. Click **sun icon** to go back to light

**Highlight:**
- "Comfortable viewing in any lighting"
- "Preference persists across sessions"

---

#### 5.2 Confidence Scoring

**Show previous answers and point out:**
- **Green badge**: "Grounded answer" (high confidence)
- **Yellow badge**: "Safe fallback" (out of scope)

**Explain:**
> "Every answer has a confidence score. If AI is uncertain, it admits it rather than fabricating information."

---

#### 5.3 Source Citations

**Click on a source chip** (e.g., "PM-KISAN Guidelines")

**Show:**
- Opens actual government PDF
- Shows page number
- Proves answer authenticity

**Highlight:**
- "Complete transparency"
- "Every claim is verifiable"
- "Links to official sources"

---

#### 5.4 Technical Details Panel

**Find an answer card with "Technical details" section**

**Expand it and show:**
- **Transcription time**: ~400ms (Groq Whisper)
- **Retrieval time**: ~600ms (RAG search)
- **Generation time**: ~1500ms (Gemini)
- **Total**: ~3-5 seconds

**Highlight:**
- "Complete performance transparency"
- "Optimized for fast responses"
- "Typical response under 5 seconds"

---

## 🎯 Impressive Demo Moments

### Key Highlights to Emphasize

1. **Voice-First Design**
   - "Notice how voice is the primary input, not an afterthought"
   - "Natural conversation, not rigid commands"

2. **Multilingual Magic**
   - "Watch UI, voice input, and voice output all change language instantly"
   - "Built for India's linguistic diversity"

3. **Grounded Intelligence**
   - "AI cites sources for every answer"
   - "No hallucinations—if unsure, it says so"
   - "94 official PDFs in knowledge base"

4. **Weather Intelligence**
   - "Doesn't just report weather—gives farming advice"
   - "Prevents wasted inputs and crop damage"

5. **Zero-Training Farm Management**
   - "No forms, no dropdowns—just speak naturally"
   - "AI understands: crop, area, location from one sentence"
   - "Generates full task plan in seconds"

6. **Task Tracking**
   - "Voice reminders for each task"
   - "Clear progress tracking"
   - "Stage-aware recommendations"

7. **Live Data**
   - "Mandi prices fetched in real-time"
   - "Weather updated continuously"
   - "No stale information"

---

## 🎤 Sample Demo Questions

### Weather
```
"What's the weather in Kolar?"
"Should I spray today in Bangalore?"
"Will it rain this week in Mysore?"
"Is tomorrow a good day for sowing in Hubli?"
```

### Mandi Prices
```
"What's the tomato price in Bangalore mandi?"
"Tell me onion prices in Karnataka"
"What is ragi selling for today?"
"Show me potato prices"
```

### Government Schemes
```
"Tell me about PM-KISAN"
"What is Kisan Credit Card?"
"Am I eligible for PM-KISAN?"
"How much subsidy for drip irrigation?"
"What is the Agriculture Infrastructure Fund?"
```

### Farm Management
```
"I want to grow tomato on 2 acres in Kolar"
"I am growing wheat on 5 acres in Bangalore"
"Register potato crop, 3 acres, Mysore village"
```

### Multilingual (Kannada)
```
"ಕೋಲಾರದಲ್ಲಿ ಹವಾಮಾನ ಏನು?" (Weather in Kolar?)
"ಬೆಂಗಳೂರು ಮಂಡಿಯಲ್ಲಿ ಈರುಳ್ಳಿ ಬೆಲೆ?" (Onion price in Bangalore mandi?)
"ಪಿಎಂ ಕಿಸಾನ್ ಬಗ್ಗೆ ಹೇಳಿ" (Tell about PM-KISAN)
```

---

## 🔧 Troubleshooting During Demo

### Mic Not Working
- **Quick fix**: Use text input instead
- **Explain**: "Voice requires HTTPS or localhost, text works everywhere"

### Slow Response
- **If >10 seconds**: "First query loads embeddings, next ones are instant"
- **Show loading states**: "Notice the progress indicators"

### Wrong Transcription
- **Rephrase**: "Let me try that again more clearly"
- **Use text**: "I'll type this one to show text mode"

### No Voice Output
- **Check**: Volume up, speaker icon not muted
- **Fallback**: "Audio available but let's focus on text for now"

### Farm Sheet Not Opening
- **Refresh page**
- **Check console** for errors
- **Skip to next feature**

---

## 📊 Demo Metrics to Mention

### Scale & Coverage
- **8,244 knowledge chunks** from 94 official PDFs
- **4 languages** supported (English, Kannada, Hindi, Tamil)
- **10+ crops** in catalog with lifecycle data
- **7-day** weather forecasts
- **Live mandi prices** from multiple sources

### Performance
- **~3-5 seconds** typical response time
- **400ms** speech-to-text (Groq Whisper)
- **600ms** knowledge retrieval (RAG)
- **1500ms** answer generation (Gemini)
- **<1 second** language switching

### Technology Stack
- **Gemini 2.0 Flash** for AI reasoning
- **Groq Whisper** for fast transcription
- **edge-tts** for natural Indian voices
- **Open-Meteo** for weather data
- **RAG with hybrid search** for knowledge retrieval

---

## 🎬 Demo Closing

### Wrap-Up Points

**Summarize:**
> "In 10 minutes, we've seen:
> - Voice and text chat in 4 Indian languages
> - Live weather forecasts with farming advice
> - Government scheme information from verified sources
> - Real-time mandi prices
> - Zero-training crop planning and task management
> - All powered by AI, grounded in real data"

### Impact Statement

> "RaithaMithra brings AI-powered farming guidance to farmers in their own language, through the most natural interface: their voice. No smartphone literacy barrier. No English requirement. Just ask, and get expert advice instantly."

### Call to Action

> "This is a fully functional prototype ready for pilot testing with real farmers. We're looking for partners to deploy this at scale in rural Karnataka."

---

## 📝 Demo Checklist

**Before Demo**:
- [ ] Server running on port 8001
- [ ] Browser open to http://127.0.0.1:8001
- [ ] Microphone tested and working
- [ ] Internet connection stable
- [ ] Screen sharing/projection ready
- [ ] Demo questions practiced

**During Demo**:
- [ ] Start with English (most accessible)
- [ ] Show voice input first
- [ ] Switch languages to show power
- [ ] Create at least one crop plan
- [ ] Complete one task
- [ ] Show source citations
- [ ] Mention confidence scoring

**After Demo**:
- [ ] Share GitHub repository link
- [ ] Offer to answer technical questions
- [ ] Provide documentation (README.md)
- [ ] Schedule follow-up if interested

---

## 🚨 What NOT to Demo

### Features Not Ready/Deployed

❌ **Phone Calling** (Twilio integration)
- Not deployed to public version
- Requires credentials and ngrok
- Mention: "Phone integration available in private build"

❌ **User Authentication**
- No login/signup yet
- Single-farmer mode currently

❌ **Multiple Farms**
- One crop plan at a time
- Multi-farm coming soon

❌ **Real-time Notifications**
- Task reminders not yet live
- Voice alerts planned

### Known Limitations to Acknowledge

⚠️ **Voice Recognition**
- Works best in quiet environment
- Indian English accent optimized
- Regional accents may need retry

⚠️ **Mandi Prices**
- May not have all mandis
- Some data from samples
- Full API coverage coming

⚠️ **Crop Catalog**
- 10+ major crops currently
- Expanding based on user needs

---

## 💡 Demo Tips

### Best Practices

1. **Start Simple**: Weather question in English
2. **Build Complexity**: Progress to schemes, then farm management
3. **Show Multilingual**: Switch to Kannada mid-demo for impact
4. **Use Voice**: Demonstrates core value proposition
5. **Highlight Sources**: Build trust with citations
6. **Show Failure Gracefully**: Out-of-scope question shows safety
7. **Practice Timing**: 10-minute version for quick pitch, 15 for deep dive

### Common Questions & Answers

**Q: How accurate is the AI?**
A: "Grounded in 94 official documents. When uncertain, it admits it rather than guessing."

**Q: Does it work offline?**
A: "Currently requires internet for AI and live data. Offline mode planned."

**Q: What languages are supported?**
A: "English, Kannada, Hindi, Tamil. More coming based on demand."

**Q: How do farmers access this?**
A: "Web app works on any smartphone browser. Phone calling integration available."

**Q: What about smartphone literacy?**
A: "Voice-first design minimizes tap requirements. Phone version needs zero screen interaction."

**Q: Is data secure?**
A: "Only preference data stored locally. No personal farm data leaves device without consent."

**Q: Cost to farmers?**
A: "Designed to be free for farmers, funded by government or NGO partnerships."

---

## 🎥 Recording the Demo

### If Recording Video

**Setup**:
- 1080p minimum resolution
- Clear audio (use good mic)
- Close unnecessary browser tabs
- Disable notifications
- Clear browser console

**Script**:
1. **0:00-0:30**: Introduction + problem statement
2. **0:30-3:00**: Voice chat demo (weather, schemes, mandi)
3. **3:00-4:30**: Multilingual switching
4. **4:30-7:30**: Farm management (create plan, track tasks)
5. **7:30-8:30**: Advanced features (themes, sources, confidence)
6. **8:30-10:00**: Wrap-up + impact statement

**Editing**:
- Add captions for voice queries
- Highlight UI changes (arrows, circles)
- Speed up slow loading (1.5x)
- Add title cards for each section

---

## 📱 Mobile Demo Variant

If demoing on phone:

1. **Find your IP**: `ipconfig | Select-String "IPv4"`
2. **Connect phone** to same WiFi
3. **Open browser**: `http://192.168.1.100:8001`
4. **Allow microphone** when prompted
5. **Show**: Responsive layout, touch-optimized buttons
6. **Highlight**: "Works on any smartphone, no app install needed"

---

**Last Updated**: Current session  
**Demo Version**: 1.0 (Web-based, no phone integration)  
**Recommended Duration**: 10-15 minutes  
**Difficulty**: Easy (no technical knowledge required)

---

**Ready to demo! Good luck! 🚀**
