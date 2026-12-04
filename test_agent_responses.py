"""Test actual agent responses to see RAG quality end-to-end."""
import asyncio
from backend.rag.store import RagStore
from backend.services.agent import FarmingAgent


async def test():
    print("Loading RAG + Agent...")
    rag = RagStore()
    agent = FarmingAgent(rag_store=rag)
    print(f"Docs: {len(rag.docs)} | Embeddings: {rag.embeddings is not None}\n")

    questions = [
        ("What is PM-KISAN? How much money do farmers get?", "en"),
        ("soil health card scheme details", "en"),
        ("kisan credit card eligibility and benefits", "en"),
        ("drip irrigation subsidy under PMKSY", "en"),
        ("what is the weather in Kolar today", "en"),
    ]

    for q, lang in questions:
        print("=" * 60)
        print(f"Q: {q}")
        result = await agent.answer(q, lang=lang)
        print(f"A: {result['text']}")
        print(f"Tools used: {result['tools']}")
        print(f"Confidence: {result['confidence']}")
        print(f"Fallback: {result['is_fallback']}")
        if result.get("sources"):
            for s in result["sources"]:
                print(f"Source: {s['title']} ({s['url']})")


asyncio.run(test())
