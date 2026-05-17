import asyncio
import time
import uuid
from typing import Dict, Optional
from ..agents.query_understanding_agent import QueryUnderstandingAgent
from ..agents.retrieval_strategy_agent import RetrievalStrategyAgent
from ..agents.reranker_agent import AdaptiveRerankerAgent
from ..agents.context_optimizer_agent import ContextOptimizerAgent
from ..agents.grounding_agent import GroundingAgent
from ..agents.judge_agent import JudgeAgent
from ..retrieval.hybrid_retriever import HybridRetriever
from ..llm.generator import Generator
from ..cache.semantic_cache import SemanticCache

class ScaleRAGOrchestrator:
    LOW_CONFIDENCE_THRESHOLD = 0.70

    def __init__(self):
        self.query_agent = QueryUnderstandingAgent()
        from ..agents.intent_classifier import IntentClassifier
        self.intent_classifier = IntentClassifier()
        self.strategy_agent = RetrievalStrategyAgent()
        self.reranker = AdaptiveRerankerAgent()
        self.context_optimizer = ContextOptimizerAgent()
        self.grounding_agent = GroundingAgent()
        self.judge_agent = JudgeAgent()
        self.retriever = HybridRetriever()
        self.generator = Generator()
        self.cache = SemanticCache()
        
        # Behavioral tracking
        from ..analytics.feedback_tracker import FeedbackTracker
        self.feedback_tracker = FeedbackTracker()

    async def prepare_query(self, query: str, behavioral_feedback: Optional[Dict] = None):
        """Run all retrieval and preparation steps before generation."""
        behavioral_feedback = behavioral_feedback or {}
        repeat_query_signal = behavioral_feedback.get("repeat_query_signal", False)

        cached = await self.cache.lookup(query)
        if cached and not repeat_query_signal:
            return {"cached": True, "cached_response": cached}

        intent_result = await self.intent_classifier.classify(query)
        intent = intent_result["intent"]
        confidence = intent_result["confidence"]

        query_analysis = await self.query_agent.analyze(query)
        query_analysis["intent"] = intent
        query_analysis["confidence"] = confidence
        query_analysis["repeat_query_signal"] = repeat_query_signal
        query_analysis["similarity_score"] = behavioral_feedback.get("similarity_score", 0.0)
        query_analysis["matched_previous_query"] = behavioral_feedback.get("matched_previous_query")
        query_analysis["repeated_within_window"] = behavioral_feedback.get("repeated_within_window", False)
        query_analysis["clarification_prompt_required"] = repeat_query_signal
        if repeat_query_signal:
            query_analysis["complexity"] = "high"

        use_intent_agent = confidence < self.LOW_CONFIDENCE_THRESHOLD
        retrieval_strategy = await self.strategy_agent.select_strategy(
            query_analysis,
            use_intent_agent=use_intent_agent
        )

        documents = await self.retriever.retrieve(query, retrieval_strategy)

        if retrieval_strategy.get("reranking", False):
            reranked_docs = await self.reranker.rerank(query, documents)
        else:
            reranked_docs = documents

        optimized_context = await self.context_optimizer.optimize(reranked_docs)

        return {
            "cached": False,
            "intent": intent,
            "intent_confidence": confidence,
            "use_intent_agent": use_intent_agent,
            "behavioral_feedback": behavioral_feedback,
            "retrieval_strategy": retrieval_strategy,
            "query_analysis": query_analysis,
            "reranked_docs": reranked_docs,
            "optimized_context": optimized_context,
        }

    async def finalize_response(self, prepared, generated_answer: str):
        grounding_result = await self.grounding_agent.validate(
            generated_answer,
            prepared["optimized_context"]
        )
        judge_result = await self.judge_agent.evaluate(
            generated_answer,
            prepared["optimized_context"]
        )

        human_review_required = False
        if grounding_result["grounding_score"] < 0.70:
            human_review_required = True
        if judge_result["confidence_score"] < 0.75:
            human_review_required = True

        final_response = {
            "intent": prepared["intent"],
            "intent_confidence": prepared["intent_confidence"],
            "use_intent_agent": prepared["use_intent_agent"],
            "retrieval_strategy": prepared["retrieval_strategy"],
            "behavioral_adaptation": {
                "repeat_query_signal": prepared["query_analysis"].get("repeat_query_signal", False),
                "forced_reranking": prepared["retrieval_strategy"].get("reranking", False),
                "clarification_prompt_used": prepared["query_analysis"].get("clarification_prompt_required", False),
                "stronger_model_expected": prepared["query_analysis"].get("repeat_query_signal", False),
            },
            "human_review_required": human_review_required,
            "answer": generated_answer,
            "grounding_score": grounding_result["grounding_score"],
            "confidence_score": judge_result["confidence_score"],
            "documents": prepared["reranked_docs"]
        }

        return final_response

    async def handle_query(self, query: str):
        """Full response path with behavioral tracking."""
        query_id = str(uuid.uuid4())
        start_time = time.time()
        
        prepared = await self.prepare_query(query)
        if prepared.get("cached"):
            response_time_ms = (time.time() - start_time) * 1000
            return {
                "query_id": query_id,
                "source": "cache",
                "response": prepared["cached_response"],
                "response_time_ms": response_time_ms
            }

        generated_answer = await self.generator.generate(
            query,
            prepared["optimized_context"],
            prepared["query_analysis"]
        )
        final_response = await self.finalize_response(prepared, generated_answer)
        response_time_ms = (time.time() - start_time) * 1000
        
        # Add tracking metadata
        final_response["query_id"] = query_id
        final_response["response_time_ms"] = response_time_ms
        
        await self.cache.store(query, final_response)
        return final_response
    
    async def get_behavioral_metrics(self):
        """Get aggregated behavioral metrics from feedback."""
        return await self.feedback_tracker.get_metrics()
    
    async def get_escalations(self, status: str = None):
        """Get escalated queries pending review."""
        return await self.feedback_tracker.get_escalations(status)
    
    async def get_feedback_patterns(self):
        """Get patterns from user feedback for routing optimization."""
        return await self.feedback_tracker.get_feedback_patterns()
