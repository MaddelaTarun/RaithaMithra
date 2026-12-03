"""CLI helper to build and cache Gemini embeddings for data/farmer-knowledge-base/database/chunks.jsonl."""

from backend.rag.store import RagStore


def main() -> None:
    store = RagStore(auto_embed=False)
    print(f"Loaded {len(store.docs)} chunks from {store.source_path}")
    if store.embeddings is not None:
        print(f"Cache already up-to-date: {store.cache_path} {store.embeddings.shape}")
        return
    ok = store.build_embeddings(batch_size=100, verbose=True)
    if ok and store.embeddings is not None:
        print(f"Saved embeddings cache to {store.cache_path} {store.embeddings.shape}")
    else:
        print("Skipped embedding build (check GEMINI_API_KEY in .env).")


if __name__ == "__main__":
    main()
