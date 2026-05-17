class RetrievalStrategyAgent:
    """
    Selects retrieval strategy based on:
    - Intent type (factual, analytical, conversational)
    - Confidence score
    - Whether intent-specific agent routing is needed
    """
    
    async def select_strategy(self, query_analysis, use_intent_agent=False):
        intent = query_analysis.get("intent", "factual")
        complexity = query_analysis.get("complexity", "low")
        repeat_query_signal = query_analysis.get("repeat_query_signal", False)
        
        # Base strategy - always include vector retrieval
        strategy = {
            "vector": True,
            "bm25": False,
            "metadata_filter": False,
            "reranking": False,
            "grounding_validation": False,
            "llm_judge": False
        }
        
        # Factual queries: need keyword matching (BM25) + vector + metadata
        if intent == "factual":
            strategy.update({
                "bm25": True,
                "metadata_filter": True,
                "reranking": True,
                "grounding_validation": True,
                "llm_judge": False
            })
        
        # Analytical queries: need full pipeline with judge
        elif intent == "analytical":
            strategy.update({
                "bm25": True,
                "metadata_filter": True,
                "reranking": True,
                "grounding_validation": True,
                "llm_judge": True
            })
        
        # Multi-hop queries: full orchestration with all validations
        elif intent == "multi_hop":
            strategy.update({
                "bm25": True,
                "metadata_filter": True,
                "reranking": True,
                "grounding_validation": True,
                "llm_judge": True
            })
        
        # Conversational queries: lighter retrieval
        elif intent == "conversational":
            strategy.update({
                "bm25": True,
                "metadata_filter": False,
                "reranking": False,
                "grounding_validation": False,
                "llm_judge": False
            })
        
        # If using intent-specific agent due to low confidence, enable all validations
        if use_intent_agent:
            strategy["reranking"] = True
            strategy["grounding_validation"] = True
            strategy["llm_judge"] = True
        
        # Complex queries might need more processing
        if complexity == "high":
            strategy["reranking"] = True
            strategy["grounding_validation"] = True

        # Similar-query retries are treated as unresolved intent and get the deepest path.
        if repeat_query_signal:
            strategy.update({
                "bm25": True,
                "metadata_filter": True,
                "reranking": True,
                "grounding_validation": True,
                "llm_judge": True,
            })
        
        return strategy
