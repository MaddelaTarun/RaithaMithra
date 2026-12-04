#!/usr/bin/env python3
"""Quick test script to verify phone integration setup."""

import asyncio
import os
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from backend.config import get_settings


def check_env_var(name: str, value: str) -> tuple[bool, str]:
    """Check if an environment variable is properly set."""
    if not value or value.strip() == "":
        return False, f"❌ {name} is not set"
    if "your_" in value.lower() or "placeholder" in value.lower():
        return False, f"❌ {name} contains placeholder value"
    return True, f"✅ {name} is set"


async def test_tts():
    """Test TTS functionality."""
    try:
        from backend.services.tts import synthesize_speech
        result = await synthesize_speech("Hello farmer", lang="en")
        if "error" in result:
            return False, f"❌ TTS failed: {result['error']}"
        if len(result["audio_bytes"]) < 1000:
            return False, "❌ TTS produced empty/invalid audio"
        return True, f"✅ TTS working ({result['voice']}, {result['latency_ms']}ms)"
    except Exception as e:
        return False, f"❌ TTS exception: {e}"


async def test_stt():
    """Test STT with a small test file."""
    try:
        from backend.services.stt import transcribe_audio
        
        # Create a tiny test wav file (1 second of silence)
        import wave
        import io
        import struct
        
        wav_buffer = io.BytesIO()
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(16000)
            # 1 second of silence
            silence = struct.pack('<h', 0) * 16000
            wav_file.writeframes(silence)
        
        wav_bytes = wav_buffer.getvalue()
        
        result = await transcribe_audio(
            audio_bytes=wav_bytes,
            mime_type="audio/wav",
            lang="en",
            filename="test.wav"
        )
        
        if "error" in result:
            return False, f"❌ STT failed: {result['error']}"
        
        return True, f"✅ STT working ({result.get('provider', 'unknown')}, {result.get('latency_ms', 0)}ms)"
    except Exception as e:
        return False, f"❌ STT exception: {e}"


async def test_agent():
    """Test agent functionality."""
    try:
        from backend.rag.store import RagStore
        from backend.services.agent import FarmingAgent
        
        rag_store = RagStore()
        agent = FarmingAgent(rag_store=rag_store)
        
        result = await agent.answer("What's the weather in Kolar?", lang="en")
        
        if result.get("is_fallback", False):
            return False, "❌ Agent returned fallback (might be API issue)"
        
        if not result.get("text"):
            return False, "❌ Agent returned empty response"
        
        confidence = result.get("confidence", 0.0)
        return True, f"✅ Agent working (confidence: {confidence})"
    except Exception as e:
        return False, f"❌ Agent exception: {e}"


async def main():
    """Run all checks."""
    print("=" * 60)
    print("RaithaMithra Phone Integration Test")
    print("=" * 60)
    print()
    
    settings = get_settings()
    
    # Check environment variables
    print("📋 Environment Variables:")
    checks = [
        check_env_var("GEMINI_API_KEY", settings.gemini_api_key),
        check_env_var("PUBLIC_URL", settings.public_url),
        check_env_var("TWILIO_ACCOUNT_SID", settings.twilio_account_sid),
        check_env_var("TWILIO_AUTH_TOKEN", settings.twilio_auth_token),
    ]
    
    # Optional but recommended
    groq_check = check_env_var("GROQ_API_KEY (optional)", settings.groq_api_key)
    if groq_check[0]:
        checks.append(groq_check)
    else:
        print(f"⚠️  GROQ_API_KEY not set (will use Gemini for STT - slower)")
    
    for ok, msg in checks:
        print(f"  {msg}")
    
    print()
    
    # Check ngrok URL format
    if settings.public_url:
        if not settings.public_url.startswith("https://"):
            print(f"  ⚠️  PUBLIC_URL should start with https:// (got: {settings.public_url})")
        elif "ngrok" in settings.public_url:
            print(f"  ✅ ngrok URL detected: {settings.public_url}")
        else:
            print(f"  ✅ Public URL: {settings.public_url}")
    print()
    
    # Test components
    print("🧪 Component Tests:")
    
    print("  Testing TTS...")
    tts_ok, tts_msg = await test_tts()
    print(f"  {tts_msg}")
    
    print("  Testing STT...")
    stt_ok, stt_msg = await test_stt()
    print(f"  {stt_msg}")
    
    print("  Testing Agent...")
    agent_ok, agent_msg = await test_agent()
    print(f"  {agent_msg}")
    
    print()
    
    # Overall status
    all_ok = all([
        all(ok for ok, _ in checks),
        tts_ok,
        stt_ok,
        agent_ok,
    ])
    
    print("=" * 60)
    if all_ok:
        print("✅ All checks passed! Phone integration is ready.")
        print()
        print("📞 Next steps:")
        print("  1. Make sure ngrok is running: ngrok http 8000")
        print("  2. Update Twilio webhook to: {}/api/voice-webhook".format(settings.public_url))
        print("  3. Call your Twilio number and test!")
    else:
        print("❌ Some checks failed. Please fix the issues above.")
        print()
        print("Common fixes:")
        print("  - Add missing API keys to .env file")
        print("  - Start ngrok: ngrok http 8000")
        print("  - Update PUBLIC_URL in .env with ngrok URL")
        print("  - Install ffmpeg: choco install ffmpeg")
    print("=" * 60)
    
    return 0 if all_ok else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
