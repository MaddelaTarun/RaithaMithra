# How to Start RaithaMithra Server

## ✅ FIXED: Pydantic v2 Compatibility

**Issue**: `regex` parameter deprecated in Pydantic v2  
**Status**: ✅ Fixed in commit `a5edf78`  
**Solution**: Changed `regex=` to `pattern=` in all Field definitions

---

## 🚀 Quick Start (3 Steps)

### 1. Make Sure You Have API Key

```bash
# Check if .env exists
Get-Content .env | Select-String "GEMINI_API_KEY"

# If not, copy example and add your key
cp .env.example .env
notepad .env  # Add your GEMINI_API_KEY
```

### 2. Install/Update Dependencies

```bash
pip install -r requirements.txt
```

### 3. Start Server

```bash
python -m uvicorn backend.main:app --reload --port 8001
```

**You should see**:
```
INFO:     Will watch for changes in these directories: ['C:\\Users\\M Sudhakar\\Desktop\\RaithaMithra']
INFO:     Uvicorn running on http://127.0.0.1:8001 (Press CTRL+C to quit)
INFO:     Started reloader process [12345] using WatchFiles
INFO:     Started server process [67890]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### 4. Open Browser

```
http://127.0.0.1:8001
```

---

## 🧪 Verify It's Working

### Test 1: Health Check

```bash
curl http://127.0.0.1:8001/api/health
```

**Expected**:
```json
{
  "ok": true,
  "gemini_configured": true,
  "rag_docs": 0,
  "rag_embeddings_ready": false
}
```

### Test 2: Ask a Question

```bash
curl -X POST http://127.0.0.1:8001/api/ask \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is PM-KISAN?",
    "lang": "en"
  }'
```

---

## 🔧 Troubleshooting

### Error: "No module named 'backend'"

**Fix**: Make sure you're in the project root directory
```bash
cd "C:\Users\M Sudhakar\Desktop\RaithaMithra"
python -m uvicorn backend.main:app --reload --port 8001
```

### Error: "GEMINI_API_KEY not configured"

**Fix**: Add your API key to .env
```bash
notepad .env
# Add: GEMINI_API_KEY=your_key_here
```

Restart the server after adding the key.

### Error: "Address already in use" (Port 8000)

**Fix**: Use a different port
```bash
python -m uvicorn backend.main:app --reload --port 8001
```

Then visit: http://127.0.0.1:8001

### Error: "PydanticUserError: 'regex' is removed"

**Status**: ✅ Already fixed in latest commit  
**Fix**: Pull latest code
```bash
git pull origin main
```

### Warning: "LF will be replaced by CRLF"

**Status**: ⚪ Harmless warning (line ending differences)  
**Action**: Ignore or add `.gitattributes` to normalize

---

## 🎯 Available Ports

If port 8000 or 8001 are busy, try:
```bash
# Port 8002
python -m uvicorn backend.main:app --reload --port 8002

# Port 3000
python -m uvicorn backend.main:app --reload --port 3000

# Any available port
python -m uvicorn backend.main:app --reload --port 9999
```

---

## 📊 Server Logs

You'll see these log types:

### 1. Startup Logs
```
INFO:     Uvicorn running on http://127.0.0.1:8001
INFO:     Application startup complete.
```

### 2. Request Logs (from our middleware)
```
2024-12-04 05:30:15 - __main__ - INFO - POST /api/ask status=200 duration=2341.52ms
2024-12-04 05:30:18 - __main__ - INFO - GET /api/health status=200 duration=5.41ms
```

### 3. Error Logs (if something fails)
```
ERROR:    Exception in ASGI application
Traceback (most recent call last):
  ...
```

---

## 🛑 Stopping the Server

### Method 1: Keyboard Shortcut
Press `CTRL + C` in the terminal

### Method 2: Kill Process (if frozen)
```bash
# Find Python processes
Get-Process | Where-Object {$_.ProcessName -eq "python"}

# Stop specific process
Stop-Process -Id <ProcessID>

# Stop all Python processes (careful!)
Get-Process | Where-Object {$_.ProcessName -eq "python"} | Stop-Process
```

---

## 📝 Common Workflow

### Development Mode (with auto-reload)
```bash
# Start server (reloads on file changes)
python -m uvicorn backend.main:app --reload --port 8001

# Edit code...
# Server automatically reloads when you save files
```

### Production Mode (no reload)
```bash
# Start server (stable, no reload)
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### With Multiple Workers (production)
```bash
# Install gunicorn
pip install gunicorn

# Start with 4 workers
gunicorn backend.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

---

## 🌐 Access from Other Devices

### Find Your IP Address
```powershell
ipconfig | Select-String "IPv4"
# Example output: IPv4 Address. . . : 192.168.1.100
```

### Start Server on All Interfaces
```bash
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8001
```

### Access from Phone/Tablet
```
http://192.168.1.100:8001
```

**Note**: Both devices must be on same WiFi network

---

## ✅ Success Indicators

### Server Started Successfully If You See:
✅ "Uvicorn running on http://..."  
✅ "Application startup complete"  
✅ No error messages in red  
✅ Browser can access the URL  

### Server Has Issues If You See:
❌ "Address already in use"  
❌ "ModuleNotFoundError"  
❌ "GEMINI_API_KEY not configured"  
❌ Python traceback errors  

---

## 🔄 After Git Pull

When you pull new changes:

```bash
# 1. Pull latest
git pull origin main

# 2. Check for new dependencies
pip install -r requirements.txt

# 3. Restart server
# Press CTRL+C to stop, then:
python -m uvicorn backend.main:app --reload --port 8001
```

---

## 📞 Still Having Issues?

1. **Check this document first** - Most issues are covered above
2. **Check the logs** - Error messages tell you what's wrong
3. **Verify prerequisites**:
   - Python 3.10+ installed
   - In correct directory
   - .env file exists with GEMINI_API_KEY
   - Dependencies installed

4. **Try clean start**:
   ```bash
   # Stop all Python processes
   Get-Process | Where-Object {$_.ProcessName -eq "python"} | Stop-Process
   
   # Reinstall dependencies
   pip install -r requirements.txt --force-reinstall
   
   # Start server
   python -m uvicorn backend.main:app --reload --port 8001
   ```

---

**Last Updated**: Current Session  
**Latest Fix**: Pydantic v2 compatibility (regex → pattern)  
**Status**: ✅ All known issues resolved
