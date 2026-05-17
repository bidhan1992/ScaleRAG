import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from .models.schemas import QueryRequest
from .orchestrator.orchestrator import ScaleRAGOrchestrator

app = FastAPI(title="ScaleRAG")
orchestrator = ScaleRAGOrchestrator()


# Request/Response models for feedback
class FeedbackRequest(BaseModel):
    query_id: str
    query: str
    session_id: str = None
    user_reaction: str  # "thumbs_up", "thumbs_down", "neutral"
    confidence_score: float
    grounding_score: float
    human_review_required: bool
    response_time_ms: float
    intent: str
    feedback_comment: str = None


class EscalationResolutionRequest(BaseModel):
    query_id: str
    human_notes: str


@app.post("/query")
async def query_rag(request: QueryRequest):
    """Query endpoint with streaming SSE response and behavioral tracking."""
    import time
    import uuid
    
    async def event_stream():
        query_start = time.time()
        query_id = str(uuid.uuid4())
        query_event = await orchestrator.feedback_tracker.track_query(
            query_id=query_id,
            query=request.query,
            session_id=request.session_id,
        )
        prepared = await orchestrator.prepare_query(
            request.query,
            behavioral_feedback={
                "repeat_query_signal": query_event.repeat_query_signal,
                "similarity_score": query_event.similarity_score,
                "matched_previous_query": query_event.matched_previous_query,
                "repeated_within_window": query_event.repeated_within_window,
            },
        )

        if prepared.get("cached"):
            payload = dict(prepared["cached_response"])
            payload["query_id"] = query_id
            payload["session_id"] = request.session_id
            payload["behavioral_feedback"] = {
                "repeat_query_signal": query_event.repeat_query_signal,
                "similarity_score": query_event.similarity_score,
                "matched_previous_query": query_event.matched_previous_query,
                "repeated_within_window": query_event.repeated_within_window,
            }
            yield f"event: final\ndata: {json.dumps(payload)}\n\n"
            return

        yield f"event: status\ndata: {json.dumps({'stage': 'generation_started', 'intent': prepared['intent']})}\n\n"

        answer_parts = []
        async for chunk in orchestrator.generator.stream_generate(
            request.query,
            prepared["optimized_context"],
            prepared["query_analysis"]
        ):
            answer_parts.append(chunk)
            yield f"event: chunk\ndata: {json.dumps({'chunk': chunk})}\n\n"

        generated_answer = "".join(answer_parts).strip()
        final_response = await orchestrator.finalize_response(prepared, generated_answer)
        
        # Add timing information for behavioral tracking
        response_time_ms = (time.time() - query_start) * 1000
        final_response["response_time_ms"] = response_time_ms
        final_response["query_id"] = query_id
        final_response["session_id"] = request.session_id
        final_response["behavioral_feedback"] = {
            "repeat_query_signal": query_event.repeat_query_signal,
            "similarity_score": query_event.similarity_score,
            "matched_previous_query": query_event.matched_previous_query,
            "repeated_within_window": query_event.repeated_within_window,
        }
        
        await orchestrator.cache.store(request.query, final_response)
        yield f"event: final\ndata: {json.dumps(final_response)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "ScaleRAG"}


# ========== FEEDBACK & ANALYTICS ENDPOINTS ==========

@app.post("/feedback")
async def submit_feedback(request: FeedbackRequest):
    """
    Submit user feedback for a query.
    
    Accepts thumbs up/down reactions and captures behavioral metrics.
    Used to improve routing and detect escalations.
    """
    feedback_record = await orchestrator.feedback_tracker.record_feedback(
        query_id=request.query_id,
        query=request.query,
        session_id=request.session_id,
        user_reaction=request.user_reaction,
        confidence_score=request.confidence_score,
        grounding_score=request.grounding_score,
        human_review_required=request.human_review_required,
        response_time_ms=request.response_time_ms,
        intent=request.intent,
        feedback_comment=request.feedback_comment
    )
    
    return {
        "status": "recorded",
        "query_id": request.query_id,
        "escalation_triggered": request.human_review_required,
        "feedback_timestamp": feedback_record.timestamp
    }


@app.get("/analytics/metrics")
async def get_metrics():
    """
    Get aggregated behavioral metrics.
    
    Returns:
    - Total queries processed
    - Satisfaction rate (thumbs up ratio)
    - Escalation rate (human review triggers)
    - Average response time
    - Per-intent breakdown
    """
    metrics = await orchestrator.get_behavioral_metrics()
    return {
        "total_queries": metrics.total_queries,
        "thumbs_up": metrics.thumbs_up_count,
        "thumbs_down": metrics.thumbs_down_count,
        "neutral": metrics.neutral_count,
        "satisfaction_rate": metrics.satisfaction_rate,
        "escalation_rate": metrics.escalation_rate,
        "avg_response_time_ms": metrics.avg_response_time_ms,
        "repeat_query_signals": metrics.repeat_query_signals,
        "repeat_query_rate": metrics.repeat_query_rate,
        "by_intent": metrics.by_intent
    }


@app.get("/analytics/escalations")
async def get_escalations(status: str = None):
    """
    Get escalated queries pending review.
    
    Status filter: "pending_review", "resolved"
    """
    escalations = await orchestrator.get_escalations(status)
    return {
        "escalations": escalations,
        "count": len(escalations)
    }


@app.get("/analytics/patterns")
async def get_patterns():
    """
    Get patterns from user feedback for routing optimization.
    
    Identifies:
    - Low grounding score correlations
    - High latency impacts
    - Intent-specific satisfaction variance
    
    Returns actionable recommendations for system tuning.
    """
    patterns = await orchestrator.get_feedback_patterns()
    return patterns


@app.post("/analytics/escalations/resolve")
async def resolve_escalation(request: EscalationResolutionRequest):
    """
    Mark an escalation as resolved with human feedback.
    
    This human feedback is then used to improve routing and validation strategies.
    """
    success = await orchestrator.feedback_tracker.mark_escalation_resolved(
        query_id=request.query_id,
        notes=request.human_notes
    )
    
    if not success:
        raise HTTPException(status_code=404, detail=f"Escalation {request.query_id} not found")
    
    return {
        "status": "resolved",
        "query_id": request.query_id,
        "timestamp": "now"
    }


@app.get("/")
async def root():
    return {
        "service": "ScaleRAG",
        "status": "running",
        "endpoints": {
            "query": "/query (POST)",
            "feedback": "/feedback (POST)",
            "analytics": {
                "metrics": "/analytics/metrics (GET)",
                "escalations": "/analytics/escalations (GET)",
                "patterns": "/analytics/patterns (GET)",
                "resolve": "/analytics/escalations/resolve (POST)"
            }
        }
    }
