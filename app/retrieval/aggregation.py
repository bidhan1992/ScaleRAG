class RetrievalAggregator:
    """
    Aggregates results from multiple retrieval sources:
    - Vector (semantic similarity)
    - BM25 (keyword matching)
    - Metadata (domain/recency filters)
    
    Combines and re-scores based on source credibility and relevance.
    """
    
    async def aggregate(self, all_results, method="weighted_score"):
        """
        Aggregate results from multiple sources.
        
        Args:
            all_results: List of documents from all sources
            method: Aggregation method (weighted_score, rrf, etc.)
        """
        if not all_results:
            return []
        
        if method == "weighted_score":
            return self._aggregate_by_weighted_score(all_results)
        else:
            # Default: sort by score
            all_results.sort(key=lambda x: x["score"], reverse=True)
            return all_results
    
    def _aggregate_by_weighted_score(self, all_results):
        """
        Aggregate using weighted scores based on source credibility.
        """
        # Source weights (semantic usually more reliable than keyword)
        source_weights = {
            "vector_db": 0.5,      # Semantic similarity
            "opensearch": 0.35,    # Keyword matching
            "metadata_index": 0.15 # Metadata filtering
        }
        
        # Re-score documents based on source weight
        rescored = []
        for doc in all_results:
            source = doc.get("source", "vector_db")
            weight = source_weights.get(source, 0.3)
            original_score = doc.get("score", 0.5)
            weighted_score = original_score * weight
            
            doc_copy = doc.copy()
            doc_copy["original_score"] = original_score
            doc_copy["source_weight"] = weight
            doc_copy["weighted_score"] = weighted_score
            rescored.append(doc_copy)
        
        # Sort by weighted score
        rescored.sort(key=lambda x: x["weighted_score"], reverse=True)
        
        return rescored
