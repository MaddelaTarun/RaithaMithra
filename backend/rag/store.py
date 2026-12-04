"""RAG store over curated docs (corpus.json) and official govt knowledge base (chunks.jsonl)."""

from __future__ import annotations

import hashlib
import json
import math
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import numpy as np
from google import genai
from google.genai import types

from backend.config import ROOT_DIR, get_settings

TOKEN_RE = re.compile(r"[\w\u0900-\u097f\u0b80-\u0bff\u0c80-\u0cff]+", re.UNICODE)
EMBED_DIM = 768
MIN_CHUNK_CHARS = 50
MIN_CHUNK_TOKENS = 5

STOPWORDS = {
    "the", "is", "are", "was", "were", "am", "be", "been", "being",
    "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "into", "about", "what", "which",
    "who", "whom", "whose", "where", "when", "why", "how", "do", "does",
    "did", "can", "could", "should", "would", "will", "shall", "may",
    "might", "my", "me", "i", "we", "you", "your", "our", "their", "this",
    "that", "these", "those", "it", "its", "much", "many", "get", "give",
    "tell", "please", "today", "there", "here", "any", "some", "have", "has",
    "money", "amount", "kannada", "hindi", "tamil", "english",
    "grow", "growing", "cultivation", "cultivate", "farming", "guide", "tips", "practices",
    "ಹಣ", "ಎಷ್ಟು", "ಏನು", "ಹೇಗೆ", "ಯಾವುದು", "ಬಗ್ಗೆ", "ನನಗೆ", "ಇಂದು",
    "पैसे", "कितना", "कितने", "क्या", "कैसे", "आज", "मुझे", "के", "में", "से", "है", "हैं", "का", "की", "को",
    "பணம்", "எவ்வளவு", "என்ன", "எப்படி", "இன்று", "எனக்கு",
}

CROP_PATTERNS: dict[str, re.Pattern[str]] = {
    "sugarcane": re.compile(r"(?:\bsugarcane\b|\bsugar\s*cane\b|\bganna\b|गन्ना|ಕಬ್ಬು|கரும்பு)", re.I),
    "paddy": re.compile(r"(?:\bpaddy\b|\brice\b|\bdhan\b|\bbasmati\b|धान|चावल|ಭತ್ತ|ಅಕ್ಕಿ|நெல்|அரிசி)", re.I),
    "ragi": re.compile(r"(?:\bragi\b|\bfinger\s+millet\b|\beleusine\b|ರಾಗಿ|रागी|கேழ்வரகு)", re.I),
    "tomato": re.compile(r"(?:\btomato(?:es)?\b|\btamatar\b|ಟೊಮೆಟೊ|टमाटर|தக்காளி)", re.I),
    "onion": re.compile(r"(?:\bonion(?:s)?\b|\bpya+j\b|ಈರುಳ್ಳಿ|प्याज|வெங்காயம்)", re.I),
    "potato": re.compile(r"(?:\bpotato(?:es)?\b|\baloo\b|ಆಲೂಗಡ್ಡೆ|आलू|உருளைக்கிழங்கு)", re.I),
    "maize": re.compile(r"(?:\bmaize\b|\bcorn\b|\bmakka\b|ಮಕ್ಕೆಜೋಳ|ಮೆಕ್ಕೆಜೋಳ|मक्का|மக்காச்சோளம்)", re.I),
    "groundnut": re.compile(r"(?:\bgroundnut\b|\bpeanut\b|ಶೇಂಗಾ|ಕಡಲೆಕಾಯಿ|मूंगफली|நிலக்கடலை)", re.I),
    "wheat": re.compile(r"(?:\bwheat\b|\bgehun\b|ಗೋಧಿ|गेहूं|கோதுமை)", re.I),
    "cotton": re.compile(r"(?:\bcotton\b|\bkapas\b|ಹತ್ತಿ|कपास|பருத்தி)", re.I),
    "jowar": re.compile(r"(?:\bjowar\b|\bsorghum\b|ಜೋಳ|ज्वार|சோளம்)", re.I),
    "bajra": re.compile(r"(?:\bbajra\b|\bpearl\s+millet\b|ಸಜ್ಜೆ|बाजरा|கம்பு)", re.I),
    "tur": re.compile(r"(?:\btur\b|\barhar\b|\bpigeon\s*pea\b|\bred\s*gram\b|ತೊಗರಿ|तूर|अरहर|துவரை)", re.I),
    "chilli": re.compile(r"(?:\bchilli(?:es)?\b|\bchili(?:es)?\b|\bmirchi\b|ಮೆಣಸಿನಕಾಯಿ|मिर्च|மிளகாய்)", re.I),
    "carrot": re.compile(r"(?:\bcarrot(?:s)?\b|\bgajar\b|ಕ್ಯಾರೆಟ್|गाजर|கேரட்)", re.I),
    "cabbage": re.compile(r"(?:\bcabbage\b|ಎಲೆಕೋಸು|पत्ता\s*गोभी|முட்டைக்கோஸ்)", re.I),
    "beans": re.compile(r"(?:\bbeans?\b|ಬೀನ್ಸ್|பீன்ஸ்)", re.I),
    "banana": re.compile(r"(?:\bbanana(?:s)?\b|ಬಾಳೆ|केला|வாழை)", re.I),
    "mango": re.compile(r"(?:\bmango(?:es)?\b|ಮಾವಿನ|आम|மாம்பழம்)", re.I),
    "coconut": re.compile(r"(?:\bcoconut\b|ತೆಂಗು|नारियल|தென்னை)", re.I),
    "arecanut": re.compile(r"(?:\barecanut\b|\bareca\s*nut\b|ಅಡಿಕೆ|सुपारी|பாக்கு)", re.I),
    "turmeric": re.compile(r"(?:\bturmeric\b|\bhaldi\b|ಅರಿಶಿನ|हल्दी|மஞ்சள்)", re.I),
    "soybean": re.compile(r"(?:\bsoybean(?:s)?\b|\bsoya\b|ಸೋಯಾಬೀನ್|सोयाबीन)", re.I),
    "bamboo": re.compile(r"(?:\bbamboo\b|ಬಿದಿರು|बांस|மூங்கில்)", re.I),
    "oilpalm": re.compile(r"(?:\boil\s*palm\b|\boilpalm\b)", re.I),
}


def extract_crops(text: str) -> frozenset[str]:
    """Return canonical crop names mentioned in text using word-boundary/script matching."""
    if not text:
        return frozenset()
    return frozenset(crop for crop, pat in CROP_PATTERNS.items() if pat.search(text))

# Multilingual & domain synonym expansions to bridge regional queries and English/official doc terms.
QUERY_EXPANSIONS: list[tuple[tuple[str, ...], str]] = [
    (("pm-kisan", "pmkisan", "pm kisan", "samman nidhi", "ಪಿಎಂ ಕಿಸಾನ್", "ಪಿಎಂ-ಕಿಸಾನ್", "ಕಿಸಾನ್ ಸಮ್ಮಾನ್", "पीएम किसान", "पीएम-किसान", "பிஎம் கிசான", "பிஎம்-கிசான"),
     "pm kisan samman nidhi 6000 installment ekyc dbt"),
    (("pmfby", "fasal bima", "crop insurance", "bima", "ಬೆಳೆ ವಿಮೆ", "ಫಸಲ್ ಭೀಮಾ", "फसल बीमा", "பயிர் காப்பீடு"),
     "pmfby pradhan mantri fasal bima yojana crop insurance premium 72 hours 14447"),
    (("kcc", "kisan credit", "credit card", "crop loan", "ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್", "ಬೆಳೆ ಸಾಲ", "किसान क्रेडिट", "फसल ऋण", "கிசான் கடன்"),
     "kcc kisan credit card short term crop loan interest 4 percent"),
    (("soil health", "soil test", "soil card", "shc", "ಮಣ್ಣಿನ ಆರೋಗ್ಯ", "ಮಣ್ಣು ಪರೀಕ್ಷೆ", "मृदा स्वास्थ्य", "मिट्टी जांच", "மண் வள"),
     "soil health card nutrients nitrogen phosphorus potassium ph kvk"),
    (("pmksy", "per drop", "drip", "sprinkler", "micro irrigation", "ಹನಿ ನೀರಾವರಿ", "ಸಿಂಪಡಣೆ ನೀರಾವರಿ", "ड्रिप", "सिंचाई", "சொட்டு நீர்"),
     "pmksy per drop more crop micro irrigation drip sprinkler subsidy"),
    (("enam", "e-nam", "national agriculture market", "ಇ-ನಾಮ್", "ई-नाम"),
     "enam national agriculture market apmc electronic trading"),
    (("raitha samparka", "raitamitra", "raita mitra", "rsk", "krishi bhagya", "fruits", "ರೈತ ಸಂಪರ್ಕ", "ರೈತ ಮಿತ್ರ"),
     "raitha samparka kendra raitamitra karnataka fruits scheme"),
    (("pesticide", "insecticide", "fungicide", "herbicide", "weedicide", "chemical", "dosage", "dose", "aphid", "blight", "pest", "thrips", "whitefly", "bollworm", "borer", "ಕೀಟನಾಶಕ", "ಕೀಟ", "ಪ್ರಮಾಣ", "कीटनाशक", "दवा", "मात्रा", "பூச்சிக்கொல்லி", "மருந்து", "அளவு"),
     "spray spraying pesticide plant protection dosage kisan call centre 1800 180 1551 kvk icar"),
    (("helpline", "call centre", "call center", "1800", "toll free", "ಸಹಾಯವಾಣಿ", "हेल्पलाइन", "உதவி எண்"),
     "kisan call centre 1800 180 1551 helpline agriculture graduates"),
    (("spray", "spraying", "foliar", "ಸಿಂಪಡಣೆ", "छिड़काव", "தெளிப்பு"),
     "icar weather spraying advisory rain wind early morning"),
    (("tomato", "ಟೊಮೆಟೊ", "टमाटर", "தக்காளி"),
     "tomato cultivation soil staking blossom end rot harvest"),
    (("ragi", "finger millet", "ರಾಗಿ", "रागी", "கேழ்வரகு"),
     "ragi finger millet cultivation spacing harvest"),
    (("irrigate", "irrigation", "waterlogging", "drainage", "ನೀರಾವರಿ", "सिंचाई", "நீர்ப்பாசனம்"),
     "imd agromet irrigation rain advisory drainage"),
]


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or "") if len(t) > 1]


def _extract_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.replace("www.", "") or "gov.in"
    except Exception:
        return "gov.in"


def _clean_title(title: str) -> str:
    cleaned = unquote(title or "").strip()
    return re.sub(r"\s+", " ", cleaned) or "Govt Document"


def _hash_normalized_bytes(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in paths:
        if p.exists():
            raw = p.read_bytes().replace(b"\r\n", b"\n")
            h.update(raw)
    return h.hexdigest()[:16]


def _expand_query(query: str) -> tuple[list[str], list[str], list[str]]:
    """Return (original_tokens, combined_tokens, expansion_only_tokens)."""
    q_lower = (query or "").lower()
    orig = [t for t in _tokenize(query) if t not in STOPWORDS]
    if not orig:
        orig = _tokenize(query)

    extra_parts: list[str] = []
    for triggers, expansion in QUERY_EXPANSIONS:
        if any(trig in q_lower for trig in triggers):
            extra_parts.append(expansion)

    extra_tokens: list[str] = []
    seen_extra: set[str] = set()
    for tok in _tokenize(" ".join(extra_parts)):
        if tok not in seen_extra and tok not in STOPWORDS:
            extra_tokens.append(tok)
            seen_extra.add(tok)

    combined = list(orig)
    seen = set(combined)
    for tok in extra_tokens:
        if tok not in seen:
            combined.append(tok)
            seen.add(tok)
    return orig, combined, extra_tokens


class RagStore:
    """In-memory hybrid vector + BM25 lexical store backed by Gemini embeddings and disk cache."""

    def __init__(self, data_dir: Path | None = None, auto_embed: bool = False) -> None:
        settings = get_settings()
        self.data_dir = data_dir or settings.data_dir
        self.kb_chunks_path = ROOT_DIR / "data" / "farmer-knowledge-base" / "database" / "chunks.jsonl"
        self.fallback_corpus_path = self.data_dir / "corpus.json"
        self.cache_path = self.data_dir / "kb_embeddings_cache.npz"
        self.curated_cache_path = self.data_dir / "embeddings_cache.npz"
        self.embed_model = settings.gemini_embed_model
        self.api_key = settings.gemini_api_key

        self.source_path = self.kb_chunks_path if self.kb_chunks_path.exists() else self.fallback_corpus_path
        self._curated_count = 0
        self.docs: list[dict[str, Any]] = self._load_docs()
        self.embeddings: np.ndarray | None = None
        self._embeddings_scope: str | None = None  # "full" | "curated" | None

        self._idf: dict[str, float] = {}
        self._doc_tf: list[dict[str, int]] = []
        self._doc_len: list[int] = []
        self._avgdl: float = 1.0
        self._build_lexical_index()

        self._load_cached_embeddings()
        if self._embeddings_scope != "full" and auto_embed and self.api_key:
            self.build_embeddings()

    def _load_curated_docs(self) -> list[dict[str, Any]]:
        if not self.fallback_corpus_path.exists():
            return []
        with self.fallback_corpus_path.open("r", encoding="utf-8") as f:
            raw_list = json.load(f)
        curated: list[dict[str, Any]] = []
        for d in raw_list:
            text = (d.get("text") or "").strip()
            if not text:
                continue
            title = d.get("title", "")
            header_crops = extract_crops(f"{d.get('doc_id', '')} {title}")
            all_crops = extract_crops(f"{d.get('doc_id', '')} {title} {text}")
            primary_crop = next(iter(header_crops)) if len(header_crops) == 1 else (
                next(iter(all_crops)) if len(all_crops) == 1 else None
            )
            curated.append(
                {
                    **d,
                    "chunk_id": d.get("doc_id", ""),
                    "scheme_name": title,
                    "category": "curated",
                    "page_number": "",
                    "verification_status": "verified_official",
                    "is_curated": True,
                    "crops": all_crops,
                    "primary_crop": primary_crop,
                }
            )
        return curated

    def _load_docs(self) -> list[dict[str, Any]]:
        curated_docs = self._load_curated_docs()
        self._curated_count = len(curated_docs)
        docs: list[dict[str, Any]] = list(curated_docs)

        if self.kb_chunks_path.exists():
            with self.kb_chunks_path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    raw = json.loads(line)
                    content = (raw.get("content") or "").strip()
                    if (
                        len(content) < MIN_CHUNK_CHARS
                        or len(_tokenize(content)) < MIN_CHUNK_TOKENS
                        or re.search(r"\.{6,}", content)
                    ):
                        continue
                    url = raw.get("document_url") or raw.get("source_url") or "https://agricoop.gov.in/"
                    title = _clean_title(raw.get("document_title") or raw.get("scheme_name") or "Govt Document")
                    scheme_name = raw.get("scheme_name", "")
                    header_crops = extract_crops(f"{raw.get('document_id', '')} {title} {scheme_name}")
                    all_crops = extract_crops(f"{title} {scheme_name} {content}")
                    primary_crop = next(iter(header_crops)) if len(header_crops) == 1 else (
                        next(iter(all_crops)) if len(all_crops) == 1 else None
                    )
                    docs.append(
                        {
                            "doc_id": raw.get("document_id", ""),
                            "chunk_id": raw.get("chunk_id", ""),
                            "title": title,
                            "scheme_name": scheme_name,
                            "category": raw.get("category", ""),
                            "domain": _extract_domain(url),
                            "url": url,
                            "tagKey": "sourceOfficial",
                            "page_number": str(raw.get("page_number") or ""),
                            "verification_status": raw.get("verification_status", "verified_official"),
                            "last_updated": raw.get("last_updated", ""),
                            "text": content,
                            "is_curated": False,
                            "crops": all_crops,
                            "primary_crop": primary_crop,
                        }
                    )
        return docs

    def _source_hash(self) -> str:
        paths = []
        if self.fallback_corpus_path.exists():
            paths.append(self.fallback_corpus_path)
        if self.kb_chunks_path.exists():
            paths.append(self.kb_chunks_path)
        return _hash_normalized_bytes(paths)

    def _curated_hash(self) -> str:
        return _hash_normalized_bytes([self.fallback_corpus_path])

    def _build_lexical_index(self) -> None:
        n_docs = max(1, len(self.docs))
        df: dict[str, int] = {}
        self._doc_tf = []
        self._doc_len = []

        for doc in self.docs:
            # Weight title, doc_id, and scheme_name tokens 2x so exact scheme/topic matches rank cleanly.
            header = f"{doc['doc_id']} {doc['title']} {doc['scheme_name']}"
            tokens = _tokenize(header) * 2 + _tokenize(doc["text"])
            counts: dict[str, int] = {}
            for tok in tokens:
                counts[tok] = counts.get(tok, 0) + 1
            self._doc_tf.append(counts)
            self._doc_len.append(max(1, len(tokens)))
            for tok in counts:
                df[tok] = df.get(tok, 0) + 1

        self._avgdl = sum(self._doc_len) / max(1, len(self._doc_len))
        self._idf = {
            tok: math.log((n_docs - freq + 0.5) / (freq + 0.5) + 1.0)
            for tok, freq in df.items()
        }

    def _load_cached_embeddings(self) -> None:
        if self.cache_path.exists():
            try:
                c_hash = self._source_hash()
                cached = np.load(self.cache_path, allow_pickle=False)
                stored_hash = str(cached["source_hash"]) if "source_hash" in cached else str(cached["corpus_hash"])
                if stored_hash == c_hash and cached["embeddings"].shape[0] == len(self.docs):
                    vecs = cached["embeddings"].astype(np.float32)
                    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
                    self.embeddings = vecs / np.where(norms == 0, 1.0, norms)
                    self._embeddings_scope = "full"
                    return
            except Exception:
                self.embeddings = None
                self._embeddings_scope = None

        if self._curated_count > 0 and self.curated_cache_path.exists():
            try:
                curated_hash = self._curated_hash()
                cached = np.load(self.curated_cache_path, allow_pickle=False)
                stored_hash = str(cached["corpus_hash"]) if "corpus_hash" in cached else str(cached["source_hash"])
                if stored_hash == curated_hash and cached["embeddings"].shape[0] == self._curated_count:
                    vecs = cached["embeddings"].astype(np.float32)
                    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
                    self.embeddings = vecs / np.where(norms == 0, 1.0, norms)
                    self._embeddings_scope = "curated"
                    return
            except Exception:
                self.embeddings = None
                self._embeddings_scope = None

    def build_embeddings(self, batch_size: int = 100, verbose: bool = False) -> bool:
        """Compute and cache Gemini embeddings for all loaded docs."""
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
        self.embeddings = (matrix / np.where(norms == 0, 1.0, norms)).astype(np.float32)
        self._embeddings_scope = "full"
        np.savez(
            self.cache_path,
            source_hash=np.array(self._source_hash()),
            embeddings=self.embeddings,
        )
        return True

    def _lexical_scores(self, query: str) -> list[float]:
        """Compute normalized BM25 + query coverage scores in [0.0, 0.95]."""
        orig_tokens, exp_tokens, extra_tokens = _expand_query(query)
        if not exp_tokens:
            return [0.0] * len(self.docs)

        k1 = 1.5
        b = 0.75
        avgdl = self._avgdl or 1.0

        # Ideal BM25 upper bound for the expanded query terms to calibrate scores.
        raw_scores: list[float] = []
        unseen_idf = math.log(len(self.docs) + 1.0)
        orig_idf_sum = sum(self._idf.get(t, unseen_idf) for t in orig_tokens) or 1.0
        extra_idf_sum = sum(self._idf.get(t, unseen_idf) for t in extra_tokens) or 1.0
        exp_idf_sum = sum(self._idf.get(t, unseen_idf) for t in exp_tokens) or 1.0

        for idx, tf_map in enumerate(self._doc_tf):
            dl = self._doc_len[idx]
            norm_len = 1.0 - b + b * (dl / avgdl)
            bm25 = 0.0
            orig_matched_idf = 0.0
            extra_matched_idf = 0.0

            for tok in exp_tokens:
                freq = tf_map.get(tok, 0)
                if freq <= 0:
                    continue
                idf = self._idf.get(tok, unseen_idf)
                bm25 += idf * (freq * (k1 + 1.0)) / (freq + k1 * norm_len)
                if tok in orig_tokens:
                    orig_matched_idf += idf
                if tok in extra_tokens:
                    extra_matched_idf += idf

            if bm25 <= 0.0:
                raw_scores.append(0.0)
                continue

            orig_cov = orig_matched_idf / orig_idf_sum
            extra_cov = (extra_matched_idf / extra_idf_sum) * 0.92 if extra_tokens else 0.0
            coverage = max(orig_cov, extra_cov)

            # Gate BM25 saturation by query term coverage so a single incidental word
            # in an out-of-scope query (e.g. "price" in "Bitcoin price") stays low.
            sat_denom = max(4.0, (extra_idf_sum if extra_tokens else exp_idf_sum) * 0.45)
            sat = bm25 / (bm25 + sat_denom)
            score = coverage * (0.55 * sat + 0.45)
            if self.docs[idx].get("is_curated") and coverage >= 0.4:
                score = min(0.95, score + 0.08)
            else:
                low_text = self.docs[idx]["text"].lower()
                if "sl. no" in low_text or "annexure" in low_text or "| p a g e" in low_text:
                    score = max(0.0, score - 0.06)
            raw_scores.append(round(min(0.95, score), 4))

        return raw_scores

    def _embed_query(self, client: genai.Client, query: str, dim: int) -> np.ndarray:
        resp = client.models.embed_content(
            model=self.embed_model,
            contents=query,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=dim,
            ),
        )
        q_vec = np.array(resp.embeddings[0].values, dtype=np.float32)
        return q_vec / (np.linalg.norm(q_vec) or 1.0)

    def _filter_candidates_by_crop(self, query_crops: frozenset[str]) -> list[int]:
        """Filter document indices by requested crop metadata before similarity ranking."""
        if not query_crops:
            return list(range(len(self.docs)))

        matching: list[int] = []
        for idx, doc in enumerate(self.docs):
            doc_crops: frozenset[str] = doc.get("crops") or frozenset()
            if not (doc_crops & query_crops):
                continue
            primary = doc.get("primary_crop")
            if primary is not None and primary not in query_crops:
                continue
            matching.append(idx)

        if not matching:
            return []

        # Prefer documents that mention ONLY the requested crop(s) and no conflicting crops
        # (so e.g. sugarcane queries never pull paddy/ragi/tomato comparison chunks).
        pure = [idx for idx in matching if not ((self.docs[idx].get("crops") or frozenset()) - query_crops)]
        if pure:
            return pure
        return matching

    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        """Return top_k grounded corpus chunks with crop-metadata pre-filtering and similarity scores."""
        if not (query or "").strip() or not self.docs:
            return []

        query_crops = extract_crops(query)
        candidate_indices = self._filter_candidates_by_crop(query_crops)
        if not candidate_indices:
            return []
        candidate_set = set(candidate_indices)

        lex_scores = self._lexical_scores(query)
        scores: list[float] | None = None

        if self.embeddings is not None and self.api_key:
            try:
                client = genai.Client(api_key=self.api_key)
                emb_dim = int(self.embeddings.shape[1])
                q_vec = self._embed_query(client, query, emb_dim)
                cosines = self.embeddings @ q_vec

                if self._embeddings_scope == "full":
                    scores = [
                        round(max(float(cosines[i]), 0.72 * float(cosines[i]) + 0.28 * lex_scores[i]), 4)
                        if i in candidate_set else 0.0
                        for i in range(len(self.docs))
                    ]
                elif self._embeddings_scope == "curated":
                    scores = [lex_scores[i] if i in candidate_set else 0.0 for i in range(len(self.docs))]
                    for i in range(min(self._curated_count, len(cosines))):
                        if i in candidate_set:
                            sem = float(cosines[i])
                            scores[i] = round(max(sem, lex_scores[i], 0.65 * sem + 0.35 * lex_scores[i]), 4)
            except Exception:
                scores = None

        if scores is None:
            scores = [lex_scores[i] if i in candidate_set else 0.0 for i in range(len(self.docs))]
            # If we don't have full embeddings but have an API key and lexical hits,
            # semantically rerank top 12 pre-filtered candidates from chunks.jsonl.
            if self.api_key:
                top_candidates = sorted(
                    candidate_indices,
                    key=lambda i: lex_scores[i],
                    reverse=True,
                )[:12]
                if any(lex_scores[i] > 0 for i in top_candidates):
                    try:
                        client = genai.Client(api_key=self.api_key)
                        q_vec = self._embed_query(client, query, EMBED_DIM)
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
                        d_vecs = np.array([e.values for e in d_resp.embeddings], dtype=np.float32)
                        d_norms = np.linalg.norm(d_vecs, axis=1, keepdims=True)
                        d_vecs = d_vecs / np.where(d_norms == 0, 1.0, d_norms)
                        sem_scores = d_vecs @ q_vec

                        for pos, doc_idx in enumerate(top_candidates):
                            sem = float(sem_scores[pos])
                            scores[doc_idx] = round(max(sem, 0.7 * sem + 0.3 * lex_scores[doc_idx]), 4)
                    except Exception:
                        pass

        # Slightly down-rank superseded guidelines so current guidelines win ties
        adjusted = [
            (idx, scores[idx] - (0.05 if self.docs[idx].get("verification_status") == "operational_guidelines_superseded" else 0.0))
            for idx in candidate_indices
        ]
        ranked = sorted(adjusted, key=lambda pair: pair[1], reverse=True)[:top_k]
        results = []
        for idx, _adj_score in ranked:
            if scores[idx] <= 0.0:
                continue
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
                    "crops": sorted(doc.get("crops") or ()),
                    "text": doc["text"],
                    "score": round(float(scores[idx]), 4),
                }
            )
        return results
