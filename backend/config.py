"""Configuration settings loaded from environment and .env file."""

from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    groq_api_key: str
    data_gov_api_key: str
    gemini_model: str
    gemini_embed_model: str
    gemini_fallback_models: tuple[str, ...]
    rag_confidence_threshold: float
    host: str
    port: int
    data_dir: Path


def get_settings() -> Settings:
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("GOOGLE_API_KEY", "").strip(),
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        data_gov_api_key=os.getenv("DATA_GOV_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        gemini_embed_model=os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001").strip(),
        gemini_fallback_models=tuple(
            m.strip() for m in os.getenv("GEMINI_FALLBACK_MODELS", "").split(",") if m.strip()
        ),
        rag_confidence_threshold=float(os.getenv("RAG_CONFIDENCE_THRESHOLD", "0.42")),
        host=os.getenv("HOST", "127.0.0.1").strip(),
        port=int(os.getenv("PORT", "8000")),
        data_dir=ROOT_DIR / "backend" / "data",
    )
