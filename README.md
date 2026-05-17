# ScaleRAG — Adaptive Routing Multi-Agent RAG

Production-ready RAG system with adaptive routing based on query intent and dynamic retrieval strategies.

## Query Flow

```
1. Intent Classification
   ├─ Input: User query
   ├─ Classifier: Semantic embedding-based classifier
   ├─ Output: Intent (factual/analytical/multi_hop/conversational) + Confidence
   │
2. Intent-Based Dynamic Routing
   ├─ If Confidence < 0.70: Use intent-specific agent routing
   ├─ If Confidence >= 0.70: Use standard pipeline
   │
3. Parallel Retrieval Strategy Selection
   ├─ Factual Queries:
   │  ├─ Vector (semantic) search
   │  ├─ BM25 (keyword) search
   │  └─ Metadata filtering
   ├─ Analytical Queries:
   │  ├─ Vector + BM25 + Metadata
   │  └─ Full validation pipeline
   ├─ Multi-hop Queries:
   │  ├─ Vector + BM25 + Metadata
   │  └─ LLM judge validation
   └─ Conversational Queries:
      ├─ Vector + BM25 only
      └─ Minimal validation
      
4. Parallel Retrieval Execution
   ├─ Vector Retriever (semantic similarity)
   ├─ BM25 Retriever (keyword matching)
   └─ Metadata Filter (domain/recency)
   
5. Aggregation (Weighted Scoring)
   ├─ Vector results: weight 0.50
   ├─ BM25 results: weight 0.35
   └─ Metadata results: weight 0.15
   
6. Adaptive Reranking (if enabled)
   ├─ Skip if top score > 0.90
   ├─ Otherwise apply position boost + quality signals
   
7. Context Optimization
   ├─ Select top-k documents
   ├─ Extract relevant content
   
8. LLM Generation
   ├─ Route to appropriate model (GPT-3.5 or GPT-4)
   ├─ Generate answer with context
   
9. Validation
   ├─ Grounding agent: Validates answer against context
   ├─ Judge agent: Evaluates confidence score
   └─ Human review if needed
```

## Project Structure

```
ScaleRAG/
├── app/
│   ├── main.py                          # FastAPI entrypoint
│   ├── config.py                        # Configuration
│   ├── orchestrator/
│   │   ├── orchestrator.py              # Main orchestration logic
│   │   └── execution_engine.py          # Placeholder for DAG execution
│   ├── agents/
│   │   ├── intent_classifier.py         # Query intent classification
│   │   ├── retrieval_strategy_agent.py  # Dynamic strategy selection
│   │   ├── reranker_agent.py            # Adaptive reranking
│   │   ├── grounding_agent.py           # Answer grounding validation
│   │   ├── judge_agent.py               # LLM judge
│   │   ├── context_optimizer_agent.py   # Context optimization
│   │   ├── query_understanding_agent.py # Query analysis
│   │   └── ab_testing_router.py         # A/B testing (future)
│   ├── retrieval/
│   │   ├── hybrid_retriever.py          # Orchestrates parallel retrieval
│   │   ├── vector_retriever.py          # Semantic search
│   │   ├── bm25_retriever.py            # Keyword search
│   │   ├── metadata_filter.py           # Metadata-based filtering
│   │   └── aggregation.py               # Multi-source aggregation
│   ├── cache/
│   │   └── semantic_cache.py            # Query result caching
│   ├── llm/
│   │   ├── llm_router.py                # Model selection
│   │   └── generator.py                 # Answer generation
│   ├── evaluation/
│   │   ├── grounding.py                 # Grounding scoring
│   │   └── judge.py                     # Quality scoring
│   ├── monitoring/
│   │   └── metrics.py                   # Prometheus metrics
│   └── models/
│       └── schemas.py                   # Pydantic schemas
├── requirements.txt
├── docker-compose.yml
└── README.md
```

## Running the Project

### 1. Install dependencies:
```bash
pip install -r requirements.txt
```

### 2. Start infrastructure:
```bash
docker-compose up
```

### 3. Run FastAPI server:
```bash
uvicorn app.main:app --reload
```

### 4. Test the API:
```bash
# Factual query
curl -X POST 'http://localhost:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "What is RAG?"}'

# Analytical query
curl -X POST 'http://localhost:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "Compare OpenSearch and Pinecone"}'

# Multi-hop query
curl -X POST 'http://localhost:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "How does retrieval impact hallucination?"}'
```

## Response Format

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
      "source": "vector_db"
    }
  ]
}
```

## Key Features

- **Intent-Based Routing**: Different pipelines for factual, analytical, multi-hop, and conversational queries
- **Parallel Retrieval**: Vector + BM25 + Metadata filtering in parallel
- **Intelligent Aggregation**: Weighted scoring from multiple sources
- **Adaptive Reranking**: Dynamic reranking based on confidence thresholds
- **Multi-Level Validation**: Grounding + LLM judge
- **Low-Confidence Handling**: Intent-specific agent routing when confidence < 0.70
- **Caching**: Semantic query caching for repeated questions
- **Monitoring**: Prometheus metrics for observability

## Future Enhancements
- LangGraph Workflow DAG
- Kafka Event Streaming
- Real Semantic Similarity Cache with Redis
- Qdrant Vector Database Integration
- Cross-Encoder Reranker
- LLM-as-a-Judge Prompt Chains
- Human Review Dashboard
- A/B Testing Framework
- Kubernetes Autoscaling
- OpenTelemetry Distributed Tracing

