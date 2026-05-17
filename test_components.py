"""
Quick test script to verify ScaleRAG components and flow.
Run this to ensure all imports work and basic flow is functional.
"""

import asyncio
import sys

async def test_intent_classifier():
    """Test intent classification."""
    print("Testing Intent Classifier...")
    from app.agents.intent_classifier import IntentClassifier
    
    classifier = IntentClassifier()
    
    test_queries = [
        "What is RAG?",
        "Compare OpenSearch and Pinecone",
        "How does retrieval impact hallucination?",
        "Hi, how are you?"
    ]
    
    for query in test_queries:
        result = await classifier.classify(query)
        print(f"  Query: '{query}'")
        print(f"    → Intent: {result['intent']}, Confidence: {result['confidence']:.3f}")
    
    print("✓ Intent Classifier OK\n")

async def test_retrieval_strategy():
    """Test retrieval strategy selection."""
    print("Testing Retrieval Strategy Agent...")
    from app.agents.retrieval_strategy_agent import RetrievalStrategyAgent
    
    strategy_agent = RetrievalStrategyAgent()
    
    test_cases = [
        {"intent": "factual", "complexity": "low", "use_intent_agent": False},
        {"intent": "analytical", "complexity": "high", "use_intent_agent": False},
        {"intent": "multi_hop", "complexity": "high", "use_intent_agent": True},
    ]
    
    for test in test_cases:
        strategy = await strategy_agent.select_strategy(test, use_intent_agent=test.pop("use_intent_agent"))
        print(f"  {test['intent']} query (complexity={test['complexity']}):")
        print(f"    → Vector: {strategy['vector']}, BM25: {strategy['bm25']}, Metadata: {strategy['metadata_filter']}")
        print(f"    → Reranking: {strategy['reranking']}, Judge: {strategy['llm_judge']}")
    
    print("✓ Retrieval Strategy Agent OK\n")

async def test_query_understanding():
    """Test query understanding agent."""
    print("Testing Query Understanding Agent...")
    from app.agents.query_understanding_agent import QueryUnderstandingAgent
    
    qa = QueryUnderstandingAgent()
    
    test_queries = [
        "What is RAG?",
        "Can you explain in detail the differences between vector databases and keyword search and how they complement each other?"
    ]
    
    for query in test_queries:
        result = await qa.analyze(query)
        print(f"  Query: '{query}'")
        print(f"    → Type: {result['query_type']}, Complexity: {result['complexity']}")
    
    print("✓ Query Understanding Agent OK\n")

async def test_reranker():
    """Test adaptive reranker."""
    print("Testing Adaptive Reranker...")
    from app.agents.reranker_agent import AdaptiveRerankerAgent
    
    reranker = AdaptiveRerankerAgent()
    
    documents = [
        {"content": "Result 1", "score": 0.85, "source": "vector_db"},
        {"content": "Result 2", "score": 0.78, "source": "opensearch"},
        {"content": "Result 3", "score": 0.72, "source": "metadata_index"},
    ]
    
    reranked = await reranker.rerank("test query", documents)
    print(f"  Input: {len(documents)} documents with scores {[d['score'] for d in documents]}")
    print(f"  Output: {len(reranked)} documents with scores {[d['score'] for d in reranked]}")
    print(f"  Reranked: {[d.get('reranked', False) for d in reranked]}")
    
    print("✓ Adaptive Reranker OK\n")

async def test_aggregation():
    """Test retrieval aggregation."""
    print("Testing Retrieval Aggregator...")
    from app.retrieval.aggregation import RetrievalAggregator
    
    aggregator = RetrievalAggregator()
    
    mixed_results = [
        {"content": "Vector result", "score": 0.91, "source": "vector_db"},
        {"content": "BM25 result", "score": 0.84, "source": "opensearch"},
        {"content": "Metadata result", "score": 0.78, "source": "metadata_index"},
    ]
    
    aggregated = await aggregator.aggregate(mixed_results)
    print(f"  Input: Mixed sources with scores {[d['score'] for d in mixed_results]}")
    print(f"  Output: Weighted aggregation")
    for doc in aggregated[:2]:  # Show top 2
        print(f"    → Score: {doc['score']:.3f}, Weighted: {doc['weighted_score']:.3f}, Source: {doc['source']}")
    
    print("✓ Retrieval Aggregator OK\n")

async def main():
    """Run all tests."""
    print("=" * 60)
    print("ScaleRAG Component Verification Tests")
    print("=" * 60 + "\n")
    
    try:
        await test_intent_classifier()
        await test_query_understanding()
        await test_retrieval_strategy()
        await test_reranker()
        await test_aggregation()
        
        print("=" * 60)
        print("✓ All component tests passed!")
        print("=" * 60)
        print("\nThe system is ready for full integration testing.")
        print("Run the FastAPI server with: uvicorn app.main:app --reload")
        
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
