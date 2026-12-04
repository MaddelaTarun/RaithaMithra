"""Quick RAG performance analysis."""
from backend.rag.store import RagStore

test_queries = [
    'PM Kisan scheme how much money per year',
    'tomato crop disease management',
    'soil health card benefits',
    'drip irrigation subsidy',
    'weather based crop insurance',
    'organic farming certification process',
    'kisan credit card eligibility',
    'minimum support price for paddy 2024',
]

rag = RagStore()
all_scores = []
for q in test_queries:
    results = rag.search(q, top_k=3)
    all_scores.extend([r['score'] for r in results])

avg = sum(all_scores) / len(all_scores)
excellent = sum(1 for s in all_scores if s > 0.7)
good = sum(1 for s in all_scores if 0.5 < s <= 0.7)
fair = sum(1 for s in all_scores if 0.3 < s <= 0.5)
poor = sum(1 for s in all_scores if s <= 0.3)

print(f'\nAverage Score: {avg:.4f}')
print(f'\nExcellent (>0.7): {excellent}/{len(all_scores)} ({excellent/len(all_scores)*100:.1f}%)')
print(f'Good (0.5-0.7):   {good}/{len(all_scores)} ({good/len(all_scores)*100:.1f}%)')
print(f'Fair (0.3-0.5):   {fair}/{len(all_scores)} ({fair/len(all_scores)*100:.1f}%)')
print(f'Poor (<0.3):      {poor}/{len(all_scores)} ({poor/len(all_scores)*100:.1f}%)')
print(f'\nStatus: {"✅ GOOD" if avg > 0.6 else "⚠️ NEEDS IMPROVEMENT"}')

if avg < 0.65:
    print('\n💡 Top Recommendations:')
    print('  1. Build vector embeddings (15-20 min)')
    print('  2. Enable semantic search for better matching')
    print('  3. Increase confidence threshold to 0.6+')
