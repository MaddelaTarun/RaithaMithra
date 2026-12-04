"""CLI helper to build and cache Gemini embeddings for the RaithaMithra knowledge base."""

from backend.rag.store import RagStore


def main() -> None:
    store = RagStore(auto_embed=False)
    print(f"Loaded {len(store.docs)} chunks (curated={store._curated_count}, source={store.source_path})")
    if store._embeddings_scope == "full" and store.embeddings is not None:
        print(f"Full cache already up-to-date: {store.cache_path} {store.embeddings.shape}")
        return
    ok = store.build_embeddings(batch_size=100, verbose=True)
    if ok and store.embeddings is not None:
        print(f"Saved embeddings cache to {store.cache_path} {store.embeddings.shape}")
    else:
        print("Skipped full embedding build (check GEMINI_API_KEY in .env).")
        if store._embeddings_scope == "curated" and store.embeddings is not None:
            print(f"Using curated embeddings cache: {store.curated_cache_path} {store.embeddings.shape}")


if __name__ == "__main__":
    main()
