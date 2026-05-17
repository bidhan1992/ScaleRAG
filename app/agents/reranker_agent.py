class AdaptiveRerankerAgent:
    """
    Reranks retrieved documents based on:
    - Relevance to query
    - Document quality signals
    - Confidence thresholds
    """
    
    async def rerank(self, query, documents):
        """
        Rerank documents. If top document has very high score (>0.90),
        skip reranking. Otherwise, apply adaptive reranking.
        """
        if not documents:
            return documents
        
        top_score = documents[0].get("score", 0)
        
        # If top result is very confident, return as-is
        if top_score > 0.90:
            return documents
        
        # Otherwise, apply adaptive boost based on quality signals
        reranked = []
        for i, doc in enumerate(documents):
            original_score = doc.get("score", 0.5)
            
            # Boost score based on position (prefer earlier results)
            position_boost = 0.02 * (1 - (i / len(documents)))
            
            # Check for quality signals
            has_source_metadata = "source" in doc
            source_boost = 0.01 if has_source_metadata else 0
            
            # Apply boosts
            new_score = original_score + position_boost + source_boost
            new_score = min(new_score, 1.0)  # Cap at 1.0
            
            doc_copy = doc.copy()
            doc_copy["original_score"] = original_score
            doc_copy["score"] = new_score
            doc_copy["reranked"] = True
            reranked.append(doc_copy)
        
        # Re-sort by new scores
        reranked.sort(key=lambda x: x["score"], reverse=True)
        
        return reranked
