# ScaleRAG - Complete Query Flow Guide

## Your Specified Flow Implementation

This document describes how the **exact flow you requested** has been implemented in ScaleRAG.

---

## Stage 1: Intent Classification
**What happens:** User query goes through the intent classifier.

### Code Implementation
- **File:** `app/agents/intent_classifier.py`
- **Method:** `IntentClassifier.classify(query)`
- **How it works:**
  1. Query is converted to embedding using SentenceTransformer
  2. Compared against intent category embeddings (factual, analytical, multi_hop, conversational)
  3. Returns: `{intent, confidence, all_scores}`

### Output Example
```python
{
    "intent": "factual",
    "confidence": 0.89,
    "all_scores": {
        "factual": 0.89,
        "analytical": 0.71,
        "multi_hop": 0.65,
        "conversational": 0.42
    }
}
```

---

## Stage 2: Confidence & Routing Decision
**What happens:** Based on confidence, determine if low-confidence routing is needed.

### Code Implementation
- **File:** `app/orchestrator/orchestrator.py`
- **Threshold:** `LOW_CONFIDENCE_THRESHOLD = 0.70`
- **Logic:**
  ```python
  if confidence < 0.70:
      use_intent_agent = True  # Route to agent-based processing
  else:
      use_intent_agent = False # Use standard pipeline
  ```

### Decision Flow
```
Confidence >= 0.70  → Standard Pipeline (faster)
Confidence < 0.70   → Intent-Specific Agent Routing (thorough)
```

---

## Stage 3: Dynamic Path Selection Based on Intent
**What happens:** Different retrieval strategies are selected based on intent type.

### Code Implementation
- **File:** `app/agents/retrieval_strategy_agent.py`
- **Method:** `RetrievalStrategyAgent.select_strategy(query_analysis, use_intent_agent)`

### Strategy Selection Rules

#### Factual Queries
```python
{
    "vector": True,           # Semantic search
    "bm25": True,            # Keyword search
    "metadata_filter": True,  # Domain/recency filtering
    "reranking": True,       # Adaptive reranking
    "grounding_validation": True,
    "llm_judge": False       # No judge needed
}
```
**Use Case:** "What is RAG?" → Needs exact facts with keyword matching

#### Analytical Queries
```python
{
    "vector": True,
    "bm25": True,
    "metadata_filter": True,
    "reranking": True,
    "grounding_validation": True,
    "llm_judge": True        # Judge for complex reasoning
}
```
**Use Case:** "Compare OpenSearch and Pinecone" → Needs comprehensive comparison

#### Multi-hop Queries
```python
{
    "vector": True,
    "bm25": True,
    "metadata_filter": True,
    "reranking": True,
    "grounding_validation": True,
    "llm_judge": True        # Full validation for complex chains
}
```
**Use Case:** "How does retrieval impact hallucination?" → Requires multi-step reasoning

#### Conversational Queries
```python
{
    "vector": True,
    "bm25": True,
    "metadata_filter": False,  # Skip filtering
    "reranking": False,       # Skip expensive reranking
    "grounding_validation": False,
    "llm_judge": False
}
```
**Use Case:** "Hi, how are you?" → Minimal overhead

---

## Stage 4: Parallel Retrieval Process
**What happens:** BM25, semantic analysis, and metadata filter run in parallel.

### Code Implementation
- **File:** `app/retrieval/hybrid_retriever.py`
- **Method:** `HybridRetriever.retrieve(query, strategy)`
- **Execution:** `await asyncio.gather(*tasks)` - All tasks run concurrently

### Three Parallel Processes

#### 1. Semantic/Vector Retrieval
- **File:** `app/retrieval/vector_retriever.py`
- **What it does:** Retrieves documents by semantic similarity
- **Output:** List of documents with similarity scores

#### 2. BM25/Keyword Retrieval (if enabled)
- **File:** `app/retrieval/bm25_retriever.py`
- **What it does:** Retrieves documents matching keywords exactly
- **Output:** List of documents with keyword match scores

#### 3. Metadata Filtering (if enabled)
- **File:** `app/retrieval/metadata_filter.py`
- **What it does:** Filters by recency, domain, source type
- **Output:** Filtered documents with metadata scores

### Example Parallel Execution
```python
# All three run at the same time
tasks = [
    self.vector.retrieve(query),      # Semantic search
    self.bm25.retrieve(query),        # Keyword search
    self.metadata.retrieve(query)     # Metadata filter
]
results = await asyncio.gather(*tasks)
# Results collected: [vector_results, bm25_results, metadata_results]
```

---

## Stage 5: Aggregation of Responses
**What happens:** Results from all retrievers are combined using weighted scoring.

### Code Implementation
- **File:** `app/retrieval/aggregation.py`
- **Method:** `RetrievalAggregator.aggregate(all_results)`
- **Strategy:** Weighted scoring based on source credibility

### Aggregation Weights
```python
source_weights = {
    "vector_db": 0.50,        # Semantic usually most reliable
    "opensearch": 0.35,       # Keyword matching
    "metadata_index": 0.15    # Metadata filtering
}
```

### Process
1. Combine all results: `vector_results + bm25_results + metadata_results`
2. Apply weights: `new_score = original_score × source_weight`
3. Re-rank by weighted score

### Example
```
Vector result:   score=0.95 → weighted = 0.95 × 0.50 = 0.475
BM25 result:     score=0.88 → weighted = 0.88 × 0.35 = 0.308
Metadata result: score=0.80 → weighted = 0.80 × 0.15 = 0.120

Final order: [0.475, 0.308, 0.120] (sorted descending)
```

---

## Stage 6: Reranking (if required)
**What happens:** Adaptive reranking based on confidence.

### Code Implementation
- **File:** `app/agents/reranker_agent.py`
- **Method:** `AdaptiveRerankerAgent.rerank(query, documents)`

### Reranking Logic
```python
if top_score > 0.90:
    return documents  # Skip reranking (already confident)
else:
    # Apply adaptive boost
    position_boost = 0.02 × (1 - position_ratio)
    quality_boost = 0.01 if has_metadata else 0
    new_score = min(original_score + position_boost + quality_boost, 1.0)
```

### When Reranking Happens
- **Enabled for:** Factual, Analytical, Multi-hop queries
- **Disabled for:** Conversational queries (speed optimization)
- **Skipped if:** Top document score > 0.90 (already confident)

---

## Stage 7: Context Optimization
**What happens:** Top documents are combined into a context window.

### Code Implementation
- **File:** `app/agents/context_optimizer_agent.py`
- **Method:** `ContextOptimizerAgent.optimize(reranked_docs)`
- **Logic:** `"\n".join([doc["content"] for doc in documents[:5]])`

### Process
1. Take top 5 reranked documents (default)
2. Extract content from each
3. Join with newlines to create context
4. Pass to LLM

---

## Stage 8: LLM Generation
**What happens:** LLM generates answer based on query + context.

### Code Implementation
- **File:** `app/llm/generator.py`
- **Method:** `Generator.generate(query, context, query_analysis)`

### Model Selection (LLM Router)
- **File:** `app/llm/llm_router.py`
- **Logic:**
  ```python
  if query_analysis["complexity"] == "high":
      return "gpt-4"      # Complex queries
  else:
      return "gpt-3.5"    # Simple queries
  ```

### Generation Flow
1. Route to appropriate LLM (GPT-4 or GPT-3.5)
2. Construct prompt with context
3. Call OpenAI API
4. Return generated answer

---

## Stage 9: Validation
**What happens:** Answer is validated for grounding and quality.

### Grounding Validation
- **File:** `app/agents/grounding_agent.py`
- **Method:** `GroundingAgent.validate(answer, context)`
- **How it works:**
  ```python
  overlap = len(set(answer.split()) & set(context.split()))
  grounding_score = min(overlap / 20, 1.0)
  ```
- **What it checks:** How much of the answer is actually supported by context

### Judge Validation
- **File:** `app/agents/judge_agent.py`
- **Method:** `JudgeAgent.evaluate(answer, context)`
- **What it returns:**
  ```python
  {
      "confidence_score": 0.92,      # Overall quality estimate
      "hallucination_risk": 0.08     # Risk of making up info
  }
  ```

### Human Review Decision
```python
human_review_required = False
if grounding_result["grounding_score"] < 0.70:
    human_review_required = True
if judge_result["confidence_score"] < 0.75:
    human_review_required = True
```

---

## Stage 10: Caching & Response
**What happens:** Result is cached and returned to user.

### Code Implementation
- **File:** `app/cache/semantic_cache.py`
- **Method:** `SemanticCache.store(query, response)`

### Cache Lookup (Beginning)
- If query is in cache, return cached response immediately
- Cache hit = instant response (no processing needed)

### Cache Storage (End)
- After full processing, store query→response mapping
- Next identical query returns instantly

---

## Complete Response Format

```json
{
  "intent": "factual",
  "intent_confidence": 0.89,
  "use_intent_agent": false,
  "retrieval_strategy": {
    "vector": true,
    "bm25": true,
    "metadata_filter": true,
    "reranking": true,
    "grounding_validation": true,
    "llm_judge": false
  },
  "human_review_required": false,
  "answer": "RAG stands for Retrieval-Augmented Generation...",
  "grounding_score": 0.92,
  "confidence_score": 0.88,
  "documents": [
    {
      "content": "...",
      "score": 0.95,
      "source": "vector_db",
      "weighted_score": 0.475,
      "reranked": true
    },
    {
      "content": "...",
      "score": 0.88,
      "source": "opensearch",
      "weighted_score": 0.308,
      "reranked": false
    }
  ]
}
```

---

## Testing the Flow

### Run Component Tests
```bash
python test_components.py
```

### Test via API
```bash
# Start server
uvicorn app.main:app --reload

# Test factual query
curl -X POST 'http://localhost:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "What is RAG?"}'

# Test analytical query
curl -X POST 'http://localhost:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "Compare OpenSearch and Pinecone"}'

# Test multi-hop query
curl -X POST 'http://localhost:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "How does retrieval impact hallucination?"}'

# Test conversational query
curl -X POST 'http://localhost:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "Hi, how are you?"}'
```

---

## Key Features Summary

✅ **Intent Classification** → Determines query type  
✅ **Confidence-based Routing** → Smart agent selection  
✅ **Dynamic Paths** → Factual/Analytical/Multi-hop/Conversational  
✅ **Parallel Retrieval** → Vector + BM25 + Metadata simultaneously  
✅ **Intelligent Aggregation** → Weighted scoring from multiple sources  
✅ **Adaptive Reranking** → Based on confidence thresholds  
✅ **Context Optimization** → Top-k document selection  
✅ **LLM Generation** → Model routing (GPT-3.5/4)  
✅ **Multi-level Validation** → Grounding + Judge  
✅ **Semantic Caching** → Instant response for repeated queries  

---

## Architecture is Complete ✓

The system is now fully implemented according to your specifications. All components are in place and interconnected to support the complete query flow you described.
