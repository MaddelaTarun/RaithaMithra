from backend.rag.store import RagStore
r = RagStore()
results = r.search('minimum support price paddy 2024', top_k=3)
for i, res in enumerate(results):
    print(f"{i+1}. [{res['score']:.3f}] {res['scheme_name']}")
    print(f"   {res['text'][:150]}")
    print()
