# RaithaMithra — Farmer Government Schemes & Agriculture Knowledge Base

## 1. Existing Project Architecture & Proposed Integration

### Existing Architecture
- **UI Prototype**: Static HTML/CSS/JS app ([index.html](../../index.html), [assets/styles.css](../../assets/styles.css), [assets/app.js](../../assets/app.js)) with no backend or database yet.
- **Demo Engine**: `assets/app.js` currently uses a deterministic `DEMOS` lookup implementing the PRD contract:
  ```js
  answer(question, lang) -> { text, sources, tools, timings_ms }
  ```
- **Languages**: Kannada (`kn`, primary MVP), Hindi (`hi`), English (`en`), Tamil (`ta`), plus Telugu (`te`) readiness in the KB.

### Proposed Integration (No Existing Code Modified)
1. **RAG Ingestion**: Load `database/chunks.jsonl` into PostgreSQL with `pgvector` (or FAISS/Chroma) using multilingual embeddings (e.g., `BAAI/bge-m3` or Sarvam/OpenAI embeddings) so Kannada/Hindi/English queries retrieve across all indexed official documents.
2. **Backend Service**: Expose a lightweight FastAPI/Node endpoint implementing `answer(question, lang)` per `PRD.md` Section 7:
   - Retrieve top-k chunks with cosine similarity & confidence gate.
   - Generate a concise 2–3 sentence spoken answer in the farmer's language, preserving exact INR amounts, dates, and eligibility rules.
   - Attach `source_url`, `document_title`, and `page_number` from chunk metadata into `sources[]` for the UI source cards.
3. **Frontend Hook**: Replace the `DEMOS` call in `assets/app.js` `ask()` with `fetch('/api/answer', ...)` when a backend is approved and connected.

## 2. Directory Structure

```text
data/farmer-knowledge-base/
  documents/          # Original downloaded official PDFs by category
  extracted/
    pdf-text/         # Page-delimited extracted text (native + OCR)
    webpage-text/     # Cleaned official portal text
    metadata/         # Per-document JSON metadata
  database/
    documents.jsonl   # Full extracted documents with metadata
    chunks.jsonl      # Section-level RAG chunks with page numbers & source URLs
    sources.json      # Verified official source registry
  reports/
    master-scheme-list.csv
    downloaded-documents.csv
    missing-documents.csv
    verification-report.csv
    duplicate-documents.csv
    failed-downloads.csv
```

## 3. Accuracy & Verification Rules
- Only official `.gov.in` / `.nic.in` / `.org.in` / `.edu.in` / official ministry storage URLs are indexed.
- Original PDFs are preserved unmodified in `documents/`.
- Pre-revised / older guidelines are tagged (`operational_guidelines_superseded`) so latest guidelines take precedence.
- Failed downloads and inaccessible SPA portals are logged transparently in `reports/failed-downloads.csv` and `reports/missing-documents.csv`.
