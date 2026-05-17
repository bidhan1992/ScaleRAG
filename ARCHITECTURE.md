# ScaleRAG Architecture & Flow Documentation

## Complete Query Processing Flow

### Stage 1: Intent Classification & Routing
```
User Query
    ↓
Intent Classifier (SentenceTransformer)
    ├─ Classifies into: factual | analytical | multi_hop | conversational
    ├─ Returns: intent + confidence score (0-1)
    ↓
Confidence Check
    ├─ If confidence >= 0.70 → Use standard pipeline
    └─ If confidence < 0.70 → Use intent-specific agent routing
```

### Stage 2: Strategy Selection
```
Selected Intent + Confidence
    ↓
Retrieval Strategy Agent
    ├─ Factual Query:
    │   ├─ vector: true
    │   ├─ bm25: true
    │   ├─ metadata_filter: true
    │   ├─ reranking: true
    │   ├─ grounding_validation: true
    │   └─ llm_judge: false
    │
    ├─ Analytical Query:
    │   ├─ vector: true
    │   ├─ bm25: true
    │   ├─ metadata_filter: true
    │   ├─ reranking: true
    │   ├─ grounding_validation: true
    │   └─ llm_judge: true
    │
    ├─ Multi-hop Query:
    │   ├─ vector: true
    │   ├─ bm25: true
    │   ├─ metadata_filter: true
    │   ├─ reranking: true
    │   ├─ grounding_validation: true
    │   └─ llm_judge: true
    │
    └─ Conversational Query:
        ├─ vector: true
        ├─ bm25: true
        ├─ metadata_filter: false
        ├─ reranking: false
        ├─ grounding_validation: false
        └─ llm_judge: false
```

### Stage 3: Parallel Retrieval
```
Retrieval Strategy
    ↓
Hybrid Retriever (Parallel Execution)
    ├─ Vector Retriever (Semantic Search)
    │   └─ Queries vector database for semantic similarity
    │
    ├─ BM25 Retriever (Keyword Search)
    │   └─ Queries OpenSearch/Elasticsearch for keyword matches
    │
    └─ Metadata Filter (if enabled)
        └─ Filters by recency, domain, source type
```

### Stage 4: Aggregation
```
[Vector Results] + [BM25 Results] + [Metadata Results]
    ↓
Retrieval Aggregator
    ├─ Weighted Scoring:
    │   ├─ Vector source weight: 0.50
    │   ├─ BM25 source weight: 0.35
    │   └─ Metadata source weight: 0.15
    │
    ├─ Re-score all documents: score = original_score × source_weight
    └─ Sort by weighted_score (descending)
```

### Stage 5: Adaptive Reranking (if enabled)
```
Aggregated Documents
    ↓
Reranking Decision
    ├─ If top_score > 0.90:
    │   └─ Skip reranking, return as-is
    │
    └─ If top_score <= 0.90:
        ├─ Apply position boost: +0.02 × (1 - position_ratio)
        ├─ Apply quality boost: +0.01 if metadata exists
        └─ Re-sort by adjusted scores
```

### Stage 6: Context Optimization
```
Reranked Documents
    ↓
Context Optimizer
    ├─ Select top-k documents (default: k=5)
    └─ Concatenate content into context window
```

### Stage 7: LLM Generation
```
Query + Context + Query Analysis
    ↓
LLM Router
    ├─ If complexity == "high" → Use GPT-4
    └─ If complexity == "low" → Use GPT-3.5
    ↓
LLM Generator
    ├─ Constructs prompt with context
    ├─ Calls OpenAI API
    └─ Returns generated answer
```

### Stage 8: Validation
```
Generated Answer + Context
    ↓
Parallel Validation
    ├─ Grounding Agent
    │   ├─ Measures word overlap between answer and context
    │   └─ Returns grounding_score (0-1)
    │
    └─ Judge Agent
        ├─ Evaluates answer quality
        ├─ Estimates hallucination risk
        └─ Returns confidence_score (0-1)
    ↓
Human Review Check
    ├─ If grounding_score < 0.70 → Flag for review
    ├─ If confidence_score < 0.75 → Flag for review
    └─ Otherwise → Ready for response
```

### Stage 9: Response & Caching
```
Final Response Assembly
    ├─ intent
    ├─ intent_confidence
    ├─ retrieval_strategy (used)
    ├─ answer (generated)
    ├─ grounding_score
    ├─ confidence_score
    ├─ documents (top-k with scores)
    └─ human_review_required (boolean)
    ↓
Semantic Cache
    └─ Store query → response mapping for future lookups
```

## Key Decision Points

1. **Confidence Check (0.70 threshold)**
   - HIGH: Use standard pipeline based on intent
   - LOW: Route to intent-specific agent for deeper analysis

2. **Intent-Specific Strategies**
   - FACTUAL: Need keyword matching (BM25) + exact grounding
   - ANALYTICAL: Full pipeline with judge for quality
   - MULTI-HOP: All validations enabled
   - CONVERSATIONAL: Minimal validation for speed

3. **Reranking Decision**
   - Top score > 0.90: Confident, skip reranking
   - Top score <= 0.90: Low confidence, apply adaptive reranking

4. **Human Review Decision**
   - Grounding < 0.70 OR Confidence < 0.75: Flag for review

## Performance Characteristics

- **Fast Path** (Conversational): Vector only, no reranking
- **Standard Path** (Factual/Analytical): Vector + BM25 + Metadata, reranking enabled
- **Thorough Path** (Multi-hop): Full pipeline with all validations
- **Cache Hit**: Instant response from semantic cache

## Future Enhancements

1. LangGraph DAG for complex workflows
2. Kafka for event streaming and async processing
3. Real semantic cache with Redis
4. Qdrant native embedding support
5. Cross-encoder reranker for production quality
6. LLM-as-a-Judge for sophisticated validation
7. Human review dashboard for flagged queries
8. A/B testing framework for strategy comparison
9. Kubernetes autoscaling
10. OpenTelemetry distributed tracing
