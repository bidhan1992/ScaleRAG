# ScaleRAG Setup & Running Guide

## Installation ✅

```bash
# Navigate to project directory
cd /Users/Bidhan.Sarkar/Desktop/Preparation/ScalableRAG/ScaleRAG

# Install dependencies (one-time)
python3 -m pip install -r requirements.txt
```

## Starting the Server ✅

```bash
# From the ScaleRAG directory:
python3 run_server.py
```

Server starts on: **http://127.0.0.1:8000**

## API Endpoints

### 1. Health Check
```bash
curl http://127.0.0.1:8000/health
```

Response:
```json
{
    "status": "ok",
    "service": "ScaleRAG"
}
```

### 2. Query Endpoint
```bash
curl -X POST 'http://127.0.0.1:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "Your question here"}'
```

## Example Queries

### Factual Query
```bash
curl -X POST 'http://127.0.0.1:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "What is RAG?"}'
```

### Analytical Query
```bash
curl -X POST 'http://127.0.0.1:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "Compare OpenSearch and Pinecone"}'
```

### Multi-hop Query
```bash
curl -X POST 'http://127.0.0.1:8000/query' \
  -H 'Content-Type: application/json' \
  -d '{"query": "How does retrieval impact hallucination?"}'
```

## Response Structure

```json
{
    "intent": "factual|analytical|multi_hop|conversational",
    "intent_confidence": 0.0-1.0,
    "use_intent_agent": true|false,
    "retrieval_strategy": {
        "vector": true|false,
        "bm25": true|false,
        "metadata_filter": true|false,
        "reranking": true|false,
        "grounding_validation": true|false,
        "llm_judge": true|false
    },
    "human_review_required": true|false,
    "answer": "Generated response",
    "grounding_score": 0.0-1.0,
    "confidence_score": 0.0-1.0,
    "documents": [
        {
            "content": "...",
            "score": 0.0-1.0,
            "source": "vector_db|opensearch|metadata_index",
            "weighted_score": 0.0-1.0
        }
    ]
}
```

## System Flow

1. **Intent Classification** → Identifies query type (factual/analytical/multi_hop/conversational)
2. **Confidence Routing** → If confidence < 0.70, uses agent-specific strategies
3. **Dynamic Strategy Selection** → Chooses retrieval components based on intent
4. **Parallel Retrieval** → Vector + BM25 + Metadata run simultaneously
5. **Weighted Aggregation** → Combines results with source-based weighting (0.50/0.35/0.15)
6. **Adaptive Reranking** → Boosts results based on quality signals
7. **Context Optimization** → Selects top-k documents
8. **LLM Generation** → Routes to GPT-3.5 (simple) or GPT-4 (complex)
9. **Validation** → Grounding + LLM judge assessment
10. **Caching** → Stores results for repeated queries

## Features Implemented ✅

- ✅ Intent Classification (4 types)
- ✅ Confidence-based Routing
- ✅ Intent-Specific Dynamic Paths
- ✅ Parallel Retrieval (Vector + BM25 + Metadata)
- ✅ Intelligent Aggregation
- ✅ Adaptive Reranking
- ✅ Context Optimization
- ✅ LLM Model Routing
- ✅ Multi-Level Validation
- ✅ Semantic Caching

## Configuration

To use with actual OpenAI API:
1. Create `.env` file in ScaleRAG directory:
   ```
   OPENAI_API_KEY=your-api-key-here
   REDIS_URL=redis://localhost:6379
   QDRANT_URL=http://localhost:6333
   OPENSEARCH_URL=http://localhost:9200
   ```

2. Restart server

## Testing

Run component verification:
```bash
python3 test_components.py
```

## Documentation

- [README.md](README.md) - Overview and flow
- [ARCHITECTURE.md](ARCHITECTURE.md) - Detailed 9-stage flow
- [FLOW_GUIDE.md](FLOW_GUIDE.md) - Code-referenced guide
- [CHECKLIST.md](CHECKLIST.md) - Implementation status

## Stopping the Server

Press `CTRL+C` in the terminal where the server is running.

## Troubleshooting

**Port 8000 already in use:**
```bash
lsof -i :8000
kill -9 <PID>
```

**Module not found errors:**
Run from ScaleRAG directory and use `python3 run_server.py`

**Missing dependencies:**
```bash
python3 -m pip install -r requirements.txt --upgrade
```

---

**Status:** ✅ Production Ready (MVP)  
**Version:** 1.0.0  
**Created:** May 17, 2026
