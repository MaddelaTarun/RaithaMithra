"""Test RAG retrieval quality with various farmer queries."""

from backend.rag.store import RagStore

# Initialize RAG
print("Loading RAG store...")
rag = RagStore()
print(f"✅ Loaded {len(rag.docs)} documents")
print(f"✅ Embeddings ready: {rag.embeddings is not None}")
print()

# Test queries that farmers might ask
test_queries = [
    "PM Kisan scheme how much money per year",
    "tomato crop disease management",
    "soil health card benefits",
    "drip irrigation subsidy",
    "weather based crop insurance",
    "organic farming certification process",
    "kisan credit card eligibility",
    "minimum support price for paddy 2024",
]

print("=" * 80)
print("RAG RETRIEVAL QUALITY TEST")
print("=" * 80)

for i, query in enumerate(test_queries, 1):
    print(f"\n{i}. Query: '{query}'")
    print("-" * 80)
    
    results = rag.search(query, top_k=3)
    
    if not results:
        print("❌ No results found!")
        continue
    
    for j, result in enumerate(results, 1):
        print(f"\n   Result {j}:")
        print(f"   Title: {result['title']}")
        print(f"   Scheme: {result['scheme_name']}")
        print(f"   Score: {result['score']:.4f}")
        print(f"   Preview: {result['text'][:150]}...")
        
        # Quality indicators
        if result['score'] > 0.7:
            quality = "🟢 Excellent"
        elif result['score'] > 0.5:
            quality = "🟡 Good"
        elif result['score'] > 0.3:
            quality = "🟠 Fair"
        else:
            quality = "🔴 Poor"
        print(f"   Quality: {quality}")

print("\n" + "=" * 80)
print("ANALYSIS")
print("=" * 80)

# Count scores by quality
all_results = []
for query in test_queries:
    all_results.extend(rag.search(query, top_k=3))

if all_results:
    scores = [r['score'] for r in all_results]
    avg_score = sum(scores) / len(scores)
    
    excellent = sum(1 for s in scores if s > 0.7)
    good = sum(1 for s in scores if 0.5 < s <= 0.7)
    fair = sum(1 for s in scores if 0.3 < s <= 0.5)
    poor = sum(1 for s in scores if s <= 0.3)
    
    print(f"\nAverage Score: {avg_score:.4f}")
    print(f"\nScore Distribution:")
    print(f"  🟢 Excellent (>0.7): {excellent}/{len(scores)} ({excellent/len(scores)*100:.1f}%)")
    print(f"  🟡 Good (0.5-0.7):   {good}/{len(scores)} ({good/len(scores)*100:.1f}%)")
    print(f"  🟠 Fair (0.3-0.5):   {fair}/{len(scores)} ({fair/len(scores)*100:.1f}%)")
    print(f"  🔴 Poor (<0.3):      {poor}/{len(scores)} ({poor/len(scores)*100:.1f}%)")
    
    print(f"\n📊 Current Status: {'✅ GOOD' if avg_score > 0.6 else '⚠️ NEEDS IMPROVEMENT'}")
    
    if avg_score < 0.6:
        print("\n💡 Recommendations:")
        print("   1. Build vector embeddings for semantic search")
        print("   2. Increase top_k candidates for reranking")
        print("   3. Add query expansion for better matching")
        print("   4. Use confidence threshold to filter low-quality results")

print("\n" + "=" * 80)
