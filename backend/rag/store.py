"""Lightweight RAG store using Gemini Embeddings + numpy cosine similarity, with lexical fallback."""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

import numpy as np
from google import genai
from google.genai import types

from backend.config import get_settings

TOKEN_RE = re.compile(r"[\w\u0900-\u097f\u0b80-\u0bff\u0c80-\u0cff]+", re.UNICODE)


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or "") if len(t) > 1]


class RagStore:
    """In-memory vector store backed by Gemini embeddings and disk cache."""

    def __init__(self, data_dir: Path | None = None) -> None:
        settings = get_settings()
        self.data_dir = data_dir or settings.data_dir
        self.corpus_path = self.data_dir / "corpus.json"
        self.cache_path = self.data_dir / "embeddings_cache.npz"
        self.embed_model = settings.gemini_embed_model
        self.api_key = settings.gemini_api_key

        self.docs: list[dict[str, Any]] = self._load_corpus()
        self.embeddings: np.ndarray | None = None
        self._idf: dict[str, float] = {}
        self._doc_tf: list[dict[str, float]] = []
        self._build_lexical_index()

        if self.api_key:
            self._init_embeddings()

    def _load_corpus(self) -> list[dict[str, Any]]:
        with self.corpus_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def _corpus_hash(self) -> str:
        raw = self.corpus_path.read_bytes()
        return hashlib.sha256(raw).hexdigest()[:16]

    def _build_lexical_index(self) -> None:
        n_docs = max(1, len(self.docs))
        df: dict[str, int] = {}
        self._doc_tf = []
        for doc in self.docs:
            tokens = _tokenize(f"{doc['title']} {doc['text']}")
            counts: dict[str, int] = {}
            for tok in tokens:
                counts[tok] = counts.get(tok, 0) + 1
            total = max(1, len(tokens))
            tf = {k: v / total for k, v in counts.items()}
            self._doc_tf.append(tf)
            for tok in counts:
                df[tok] = df.get(tok, 0) + 1
        self._idf = {tok: math.log((n_docs + 1) / (freq + 1)) + 1.0 for tok, freq in df.items()}

    def _init_embeddings(self) -> None:
        c_hash = self._corpus_hash()
        if self.cache_path.exists():
            try:
                cached = np.load(self.cache_path, allow_pickle=False)
                if str(cached["corpus_hash"]) == c_hash and cached["embeddings"].shape[0] == len(self.docs):
                    self.embeddings = cached["embeddings"]
                    return
            except Exception:
                pass

        try:
            client = genai.Client(api_key=self.api_key)
            texts = [f"{d['title']}\n{d['text']}" for d in self.docs]
            resp = client.models.embed_content(
                model=self.embed_model,
                contents=texts,
                config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
            )
            vectors = np.array([e.values for e in resp.embeddings], dtype=np.float32)
            norms = np.linalg.norm(vectors, axis=1, keepdims=True)
            norms = np.where(norms == 0, 1.0, norms)
            self.embeddings = vectors / norms
            np.savez(self.cache_path, corpus_hash=np.array(c_hash), embeddings=self.embeddings)
        except Exception:
            # Leave embeddings as None; lexical fallback remains active
            self.embeddings = None

    def _lexical_scores(self, query: str) -> list[float]:
        q_tokens = _tokenize(query)
        if not q_tokens:
            return [0.0] * len(self.docs)
        q_vec: dict[str, float] = {}
        for tok in q_tokens:
            q_vec[tok] = q_vec.get(tok, 0.0) + self._idf.get(tok, 1.0)
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

        scores: list[float] = []
        for tf in self._doc_tf:
            dot = sum(q_vec[t] * (tf[t] * self._idf.get(t, 1.0)) for t in q_vec if t in tf)
            d_norm = math.sqrt(sum((tf[t] * self._idf.get(t, 1.0)) ** 2 for t in tf)) or 1.0
            scores.append(dot / (q_norm * d_norm))
        return scores

    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        """Return top_k grounded corpus chunks with similarity scores."""
        if not (query or "").strip():
            return []

        scores: list[float] | None = None
        if self.embeddings is not None and self.api_key:
            try:
                client = genai.Client(api_key=self.api_key)
                resp = client.models.embed_content(
                    model=self.embed_model,
                    contents=query,
                    config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
                )
                q_vec = np.array(resp.embeddings[0].values, dtype=np.float32)
                q_norm = np.linalg.norm(q_vec) or 1.0
                q_vec = q_vec / q_norm
                cosines = self.embeddings @ q_vec
                scores = [float(x) for x in cosines]
            except Exception:
                scores = None

        if scores is None:
            scores = self._lexical_scores(query)

        ranked = sorted(enumerate(scores), key=lambda pair: pair[1], reverse=True)[:top_k]
        results = []
        for idx, score in ranked:
            doc = self.docs[idx]
            results.append(
                {
                    "doc_id": doc["doc_id"],
                    "title": doc["title"],
                    "domain": doc["domain"],
                    "url": doc["url"],
                    "tagKey": doc["tagKey"],
                    "last_updated": doc["last_updated"],
                    "text": doc["text"],
                    "score": round(float(score), 4),
                }
            )
        return results
