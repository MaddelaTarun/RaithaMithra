"""RAG store over the official govt knowledge base (chunks.jsonl) using Gemini Embeddings + numpy."""

from __future__ import annotations

import hashlib
import json
import math
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import numpy as np
from google import genai
from google.genai import types

from backend.config import ROOT_DIR, get_settings

TOKEN_RE = re.compile(r"[\w\u0900-\u097f\u0b80-\u0bff\u0c80-\u0cff]+", re.UNICODE)
EMBED_DIM = 768


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or "") if len(t) > 1]


def _extract_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.replace("www.", "") or "gov.in"
    except Exception:
        return "gov.in"


class RagStore:
    """In-memory vector + lexical store backed by Gemini embeddings and disk cache."""

    def __init__(self, data_dir: Path | None = None, auto_embed: bool = False) -> None:
        settings = get_settings()
        self.data_dir = data_dir or settings.data_dir
        self.kb_chunks_path = ROOT_DIR / "data" / "farmer-knowledge-base" / "database" / "chunks.jsonl"
        self.fallback_corpus_path = self.data_dir / "corpus.json"
        self.cache_path = self.data_dir / "kb_embeddings_cache.npz"
        self.embed_model = settings.gemini_embed_model
        self.api_key = settings.gemini_api_key

        self.source_path = self.kb_chunks_path if self.kb_chunks_path.exists() else self.fallback_corpus_path
        self.docs: list[dict[str, Any]] = self._load_docs()
        self.embeddings: np.ndarray | None = None
        self._idf: dict[str, float] = {}
        self._doc_tf: list[dict[str, float]] = []
        self._build_lexical_index()

        self._load_cached_embeddings()
        if self.embeddings is None and auto_embed and self.api_key:
            self.build_embeddings()

    def _load_docs(self) -> list[dict[str, Any]]:
        if self.source_path == self.kb_chunks_path:
            docs: list[dict[str, Any]] = []
            with self.kb_chunks_path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    raw = json.loads(line)
                    content = (raw.get("content") or "").strip()
                    if not content:
                        continue
                    url = raw.get("document_url") or raw.get("source_url") or "https://agricoop.gov.in/"
                    docs.append(
                        {
                            "doc_id": raw.get("document_id", ""),
                            "chunk_id": raw.get("chunk_id", ""),
                            "title": raw.get("document_title") or raw.get("scheme_name") or "Govt Document",
                            "scheme_name": raw.get("scheme_name", ""),
                            "category": raw.get("category", ""),
                            "domain": _extract_domain(url),
                            "url": url,
                            "tagKey": "sourceOfficial",
                            "page_number": str(raw.get("page_number") or ""),
                            "verification_status": raw.get("verification_status", "verified_official"),
                            "last_updated": raw.get("last_updated", ""),
                            "text": content,
                        }
                    )
            return docs

        with self.fallback_corpus_path.open("r", encoding="utf-8") as f:
            raw_list = json.load(f)
        return [
            {
                **d,
                "chunk_id": d.get("doc_id", ""),
                "scheme_name": d.get("title", ""),
                "category": "curated",
                "page_number": "",
                "verification_status": "verified_official",
            }
            for d in raw_list
        ]

    def _source_hash(self) -> str:
        h = hashlib.sha256()
        with self.source_path.open("rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()[:16]

    def _build_lexical_index(self) -> None:
        n_docs = max(1, len(self.docs))
        df: dict[str, int] = {}
        self._doc_tf = []
        for doc in self.docs:
            tokens = _tokenize(f"{doc['title']} {doc['scheme_name']} {doc['text']}")
            counts: dict[str, int] = {}
            for tok in tokens:
                counts[tok] = counts.get(tok, 0) + 1
            total = max(1, len(tokens))
            tf = {k: v / total for k, v in counts.items()}
            self._doc_tf.append(tf)
            for tok in counts:
                df[tok] = df.get(tok, 0) + 1
        self._idf = {tok: math.log((n_docs + 1) / (freq + 1)) + 1.0 for tok, freq in df.items()}

    def _load_cached_embeddings(self) -> None:
        if not self.cache_path.exists():
            return
        try:
            c_hash = self._source_hash()
            cached = np.load(self.cache_path, allow_pickle=False)
            if str(cached["source_hash"]) == c_hash and cached["embeddings"].shape[0] == len(self.docs):
                self.embeddings = cached["embeddings"]
        except Exception:
            self.embeddings = None

    def build_embeddings(self, batch_size: int = 100, verbose: bool = False) -> bool:
        """Compute and cache Gemini embeddings for all loaded chunks."""
        if not self.api_key or not self.docs:
            return False

        client = genai.Client(api_key=self.api_key)
        all_vecs: list[np.ndarray] = []
        total = len(self.docs)

        for start in range(0, total, batch_size):
            batch = self.docs[start : start + batch_size]
            texts = [
                f"{d['title']} | {d['scheme_name']}\n{d['text'][:1800]}"
                for d in batch
            ]
            for attempt in range(4):
                try:
                    resp = client.models.embed_content(
                        model=self.embed_model,
                        contents=texts,
                        config=types.EmbedContentConfig(
                            task_type="RETRIEVAL_DOCUMENT",
                            output_dimensionality=EMBED_DIM,
                        ),
                    )
                    vecs = np.array([e.values for e in resp.embeddings], dtype=np.float32)
                    all_vecs.append(vecs)
                    break
                except Exception as exc:
                    if attempt == 3:
                        raise RuntimeError(f"Embedding batch {start} failed: {exc}") from exc
                    time.sleep(1.5 * (attempt + 1))

            if verbose and ((start // batch_size) % 10 == 0 or start + batch_size >= total):
                print(f"Embedded {min(start + batch_size, total)}/{total} chunks...")

        matrix = np.vstack(all_vecs)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        self.embeddings = (matrix / norms).astype(np.float32)
        np.savez(
            self.cache_path,
            source_hash=np.array(self._source_hash()),
            embeddings=self.embeddings,
        )
        return True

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
                    config=types.EmbedContentConfig(
                        task_type="RETRIEVAL_QUERY",
                        output_dimensionality=EMBED_DIM,
                    ),
                )
                q_vec = np.array(resp.embeddings[0].values, dtype=np.float32)
                q_norm = np.linalg.norm(q_vec) or 1.0
                q_vec = q_vec / q_norm
                cosines = self.embeddings @ q_vec
                scores = [float(x) for x in cosines]
            except Exception:
                scores = None

        if scores is None:
            lex_scores = self._lexical_scores(query)
            # Two-stage hybrid: pick top 12 lexical candidates across all 8,244 chunks,
            # then semantically rerank them with Gemini embeddings (13 requests <= Free Tier limit).
            top_candidates = sorted(
                range(len(self.docs)),
                key=lambda i: lex_scores[i],
                reverse=True,
            )[:12]
            if self.api_key and any(lex_scores[i] > 0 for i in top_candidates):
                try:
                    client = genai.Client(api_key=self.api_key)
                    q_resp = client.models.embed_content(
                        model=self.embed_model,
                        contents=query,
                        config=types.EmbedContentConfig(
                            task_type="RETRIEVAL_QUERY",
                            output_dimensionality=EMBED_DIM,
                        ),
                    )
                    cand_texts = [
                        f"{self.docs[i]['title']} | {self.docs[i]['scheme_name']}\n{self.docs[i]['text'][:1800]}"
                        for i in top_candidates
                    ]
                    d_resp = client.models.embed_content(
                        model=self.embed_model,
                        contents=cand_texts,
                        config=types.EmbedContentConfig(
                            task_type="RETRIEVAL_DOCUMENT",
                            output_dimensionality=EMBED_DIM,
                        ),
                    )
                    q_vec = np.array(q_resp.embeddings[0].values, dtype=np.float32)
                    q_vec = q_vec / (np.linalg.norm(q_vec) or 1.0)
                    d_vecs = np.array([e.values for e in d_resp.embeddings], dtype=np.float32)
                    d_norms = np.linalg.norm(d_vecs, axis=1, keepdims=True)
                    d_vecs = d_vecs / np.where(d_norms == 0, 1.0, d_norms)
                    sem_scores = d_vecs @ q_vec

                    scores = list(lex_scores)
                    for pos, doc_idx in enumerate(top_candidates):
                        scores[doc_idx] = float(sem_scores[pos])
                except Exception:
                    scores = lex_scores
            else:
                scores = lex_scores

        # Slightly down-rank superseded guidelines so current guidelines win ties
        adjusted = [
            (idx, s - 0.05 if self.docs[idx].get("verification_status") == "operational_guidelines_superseded" else s)
            for idx, s in enumerate(scores)
        ]
        ranked = sorted(adjusted, key=lambda pair: pair[1], reverse=True)[:top_k]
        results = []
        for idx, _adj_score in ranked:
            doc = self.docs[idx]
            results.append(
                {
                    "doc_id": doc["doc_id"],
                    "chunk_id": doc.get("chunk_id", ""),
                    "title": doc["title"],
                    "scheme_name": doc.get("scheme_name", ""),
                    "page_number": doc.get("page_number", ""),
                    "domain": doc["domain"],
                    "url": doc["url"],
                    "tagKey": doc["tagKey"],
                    "last_updated": doc["last_updated"],
                    "text": doc["text"],
                    "score": round(float(scores[idx]), 4),
                }
            )
        return results
