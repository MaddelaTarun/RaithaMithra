"""Build embeddings for all KB chunks. Run once, takes ~15-20 min."""
import time
from backend.rag.store import RagStore

print("Loading knowledge base...")
r = RagStore()
print(f"Loaded {len(r.docs)} chunks")
print(f"Embeddings already cached: {r.embeddings is not None}")
print()

if r.embeddings is not None:
    print("Embeddings already built! Nothing to do.")
    print(f"Shape: {r.embeddings.shape}")
else:
    print("Building embeddings now...")
    print("This takes ~15-20 minutes. Do not close terminal.")
    print()
    t_start = time.perf_counter()
    ok = r.build_embeddings(batch_size=50, verbose=True)
    elapsed = int(time.perf_counter() - t_start)
    if ok:
        print(f"\nDone in {elapsed//60}m {elapsed%60}s!")
        print(f"Shape: {r.embeddings.shape}")
        print(f"Saved to: {r.cache_path}")
    else:
        print("Failed - check GEMINI_API_KEY in .env")
