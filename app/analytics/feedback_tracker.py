"""
User feedback and behavioral tracking system.

Captures:
- Thumbs up/down reactions
- Query patterns
- Repeated/similar query retries
- Response satisfaction
- Escalation flags
"""
import re
from difflib import SequenceMatcher
from datetime import datetime
from typing import List, Dict, Optional
from pydantic import BaseModel


class FeedbackRecord(BaseModel):
    query_id: str
    query: str
    session_id: Optional[str] = None
    user_reaction: str  # "thumbs_up", "thumbs_down", "neutral"
    confidence_score: float
    grounding_score: float
    human_review_required: bool
    response_time_ms: float
    intent: str
    feedback_comment: Optional[str] = None
    timestamp: str


class QueryEvent(BaseModel):
    query_id: str
    query: str
    session_id: str
    timestamp: str
    repeat_query_signal: bool = False
    similarity_score: float = 0.0
    matched_previous_query: Optional[str] = None
    repeated_within_window: bool = False


class BehavioralMetrics(BaseModel):
    """Aggregated behavioral metrics"""
    total_queries: int
    thumbs_up_count: int
    thumbs_down_count: int
    neutral_count: int
    satisfaction_rate: float  # thumbs_up / total
    avg_response_time_ms: float
    escalation_rate: float  # human_review_required / total
    repeat_query_signals: int
    repeat_query_rate: float
    by_intent: Dict[str, Dict]  # Per-intent metrics


class FeedbackTracker:
    """In-memory feedback and behavioral tracking."""
    REPEAT_QUERY_SIMILARITY_THRESHOLD = 0.85
    REPEAT_QUERY_WINDOW_SECONDS = 600
    STOPWORDS = {
        "a", "an", "the", "is", "are", "was", "were", "what", "how", "why",
        "can", "could", "would", "should", "you", "me", "i", "we", "they",
        "do", "does", "did", "to", "for", "of", "in", "on", "at", "about",
        "please", "explain", "tell", "show"
    }
    
    def __init__(self):
        self.feedback_log: List[FeedbackRecord] = []
        self.query_history: List[QueryEvent] = []
        self.escalation_queue: List[Dict] = []
        self.metrics_cache = None

    def _normalize_session_id(self, session_id: Optional[str]) -> str:
        return session_id or "anonymous"

    def _meaningful_tokens(self, text: str) -> set[str]:
        return {
            token for token in re.findall(r"\b[a-z0-9]+\b", text.lower())
            if token not in self.STOPWORDS
        }

    def _query_similarity(self, left: str, right: str) -> float:
        sequence_ratio = SequenceMatcher(None, left.lower().strip(), right.lower().strip()).ratio()
        left_tokens = self._meaningful_tokens(left)
        right_tokens = self._meaningful_tokens(right)
        if left_tokens and right_tokens:
            token_overlap = len(left_tokens & right_tokens) / len(left_tokens | right_tokens)
            return max(sequence_ratio, token_overlap)
        return sequence_ratio

    async def track_query(self, query_id: str, query: str, session_id: Optional[str] = None) -> QueryEvent:
        """Track raw query behavior to detect repeated/reformulated retries."""
        normalized_session_id = self._normalize_session_id(session_id)
        now = datetime.utcnow()

        repeat_query_signal = False
        matched_previous_query = None
        highest_similarity = 0.0
        repeated_within_window = False

        for previous_event in reversed(self.query_history):
            if previous_event.session_id != normalized_session_id:
                continue

            previous_time = datetime.fromisoformat(previous_event.timestamp)
            age_seconds = (now - previous_time).total_seconds()
            if age_seconds > self.REPEAT_QUERY_WINDOW_SECONDS:
                continue

            similarity = self._query_similarity(query, previous_event.query)
            if similarity > highest_similarity:
                highest_similarity = similarity
                matched_previous_query = previous_event.query
                repeated_within_window = True

            if similarity >= self.REPEAT_QUERY_SIMILARITY_THRESHOLD:
                repeat_query_signal = True
                break

        event = QueryEvent(
            query_id=query_id,
            query=query,
            session_id=normalized_session_id,
            timestamp=now.isoformat(),
            repeat_query_signal=repeat_query_signal,
            similarity_score=highest_similarity,
            matched_previous_query=matched_previous_query,
            repeated_within_window=repeated_within_window,
        )
        self.query_history.append(event)
        return event
    
    async def record_feedback(
        self,
        query_id: str,
        query: str,
        session_id: Optional[str],
        user_reaction: str,
        confidence_score: float,
        grounding_score: float,
        human_review_required: bool,
        response_time_ms: float,
        intent: str,
        feedback_comment: Optional[str] = None
    ) -> FeedbackRecord:
        """Record user feedback after query resolution."""
        
        record = FeedbackRecord(
            query_id=query_id,
            query=query,
            session_id=self._normalize_session_id(session_id),
            user_reaction=user_reaction,
            confidence_score=confidence_score,
            grounding_score=grounding_score,
            human_review_required=human_review_required,
            response_time_ms=response_time_ms,
            intent=intent,
            feedback_comment=feedback_comment,
            timestamp=datetime.utcnow().isoformat()
        )
        
        self.feedback_log.append(record)
        
        # If escalation was required, add to escalation queue
        if human_review_required:
            self.escalation_queue.append({
                "query_id": query_id,
                "query": query,
                "feedback_record": record,
                "status": "pending_review",
                "created_at": datetime.utcnow().isoformat()
            })
        
        # Invalidate metrics cache
        self.metrics_cache = None
        
        return record
    
    async def get_metrics(self) -> BehavioralMetrics:
        """Compute aggregated behavioral metrics."""
        repeat_query_signals = sum(1 for event in self.query_history if event.repeat_query_signal)

        if not self.feedback_log:
            return BehavioralMetrics(
                total_queries=0,
                thumbs_up_count=0,
                thumbs_down_count=0,
                neutral_count=0,
                satisfaction_rate=0.0,
                avg_response_time_ms=0.0,
                escalation_rate=0.0,
                repeat_query_signals=repeat_query_signals,
                repeat_query_rate=repeat_query_signals / len(self.query_history) if self.query_history else 0.0,
                by_intent={}
            )
        
        total = len(self.feedback_log)
        thumbs_up = sum(1 for f in self.feedback_log if f.user_reaction == "thumbs_up")
        thumbs_down = sum(1 for f in self.feedback_log if f.user_reaction == "thumbs_down")
        neutral = sum(1 for f in self.feedback_log if f.user_reaction == "neutral")
        
        escalated = sum(1 for f in self.feedback_log if f.human_review_required)
        avg_response_time = sum(f.response_time_ms for f in self.feedback_log) / total
        # Per-intent breakdown
        by_intent = {}
        intents = set(f.intent for f in self.feedback_log)
        for intent in intents:
            intent_records = [f for f in self.feedback_log if f.intent == intent]
            intent_up = sum(1 for f in intent_records if f.user_reaction == "thumbs_up")
            intent_total = len(intent_records)
            by_intent[intent] = {
                "total": intent_total,
                "thumbs_up": intent_up,
                "satisfaction_rate": intent_up / intent_total if intent_total > 0 else 0.0,
                "avg_confidence": sum(f.confidence_score for f in intent_records) / intent_total,
                "avg_grounding": sum(f.grounding_score for f in intent_records) / intent_total,
            }
        
        return BehavioralMetrics(
            total_queries=total,
            thumbs_up_count=thumbs_up,
            thumbs_down_count=thumbs_down,
            neutral_count=neutral,
            satisfaction_rate=thumbs_up / total if total > 0 else 0.0,
            avg_response_time_ms=avg_response_time,
            escalation_rate=escalated / total if total > 0 else 0.0,
            repeat_query_signals=repeat_query_signals,
            repeat_query_rate=repeat_query_signals / len(self.query_history) if self.query_history else 0.0,
            by_intent=by_intent
        )
    
    async def get_escalations(self, status: Optional[str] = None) -> List[Dict]:
        """Retrieve escalated queries pending review."""
        if status:
            return [e for e in self.escalation_queue if e["status"] == status]
        return self.escalation_queue
    
    async def mark_escalation_resolved(self, query_id: str, notes: str) -> bool:
        """Mark an escalation as resolved with human feedback."""
        for escalation in self.escalation_queue:
            if escalation["query_id"] == query_id:
                escalation["status"] = "resolved"
                escalation["resolved_at"] = datetime.utcnow().isoformat()
                escalation["human_notes"] = notes
                return True
        return False
    
    async def get_feedback_patterns(self) -> Dict:
        """Identify patterns in user feedback for routing optimization."""
        patterns = []
        repeated_queries = [event for event in self.query_history if event.repeat_query_signal]

        if not self.feedback_log and not repeated_queries:
            return {"patterns": [], "total_analyzed": 0, "total_patterns": 0, "repeat_query_signals": 0}
        
        # Pattern 1: Low grounding score + thumbs down correlation
        low_grounding_downvotes = [
            f for f in self.feedback_log 
            if f.grounding_score < 0.5 and f.user_reaction == "thumbs_down"
        ]
        if len(low_grounding_downvotes) > 0:
            patterns.append({
                "name": "low_grounding_affects_satisfaction",
                "count": len(low_grounding_downvotes),
                "recommendation": "Increase grounding validation threshold"
            })
        
        # Pattern 2: High response time + thumbs down
        slow_downvotes = [
            f for f in self.feedback_log 
            if f.response_time_ms > 2000 and f.user_reaction == "thumbs_down"
        ]
        if len(slow_downvotes) > 0:
            patterns.append({
                "name": "high_latency_reduces_satisfaction",
                "count": len(slow_downvotes),
                "recommendation": "Optimize retrieval or caching strategy"
            })
        
        # Pattern 3: Intent-specific satisfaction variance
        intent_metrics = {}
        for f in self.feedback_log:
            if f.intent not in intent_metrics:
                intent_metrics[f.intent] = {"up": 0, "down": 0}
            if f.user_reaction == "thumbs_up":
                intent_metrics[f.intent]["up"] += 1
            elif f.user_reaction == "thumbs_down":
                intent_metrics[f.intent]["down"] += 1
        
        for intent, counts in intent_metrics.items():
            total = counts["up"] + counts["down"]
            if total > 0 and counts["down"] / total > 0.3:
                patterns.append({
                    "name": f"low_satisfaction_for_{intent}",
                    "count": counts["down"],
                    "rate": counts["down"] / total,
                    "recommendation": f"Review routing strategy for {intent} queries"
                })

        # Pattern 4: Similar query retries indicate unresolved intent
        if repeated_queries:
            patterns.append({
                "name": "repeat_query_indicates_dissatisfaction",
                "count": len(repeated_queries),
                "threshold": self.REPEAT_QUERY_SIMILARITY_THRESHOLD,
                "window_seconds": self.REPEAT_QUERY_WINDOW_SECONDS,
                "recommendation": "Use deeper retrieval or clarification prompts when users retry similar queries"
            })
        
        return {
            "patterns": patterns,
            "total_analyzed": max(len(self.feedback_log), len(self.query_history)),
            "total_patterns": len(patterns),
            "repeat_query_signals": len(repeated_queries)
        }
