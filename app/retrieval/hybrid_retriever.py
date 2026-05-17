import asyncio
from .vector_retriever import VectorRetriever
from .bm25_retriever import BM25Retriever
from .metadata_filter import MetadataFilter
from .aggregation import RetrievalAggregator

class HybridRetriever:
    """
    Performs parallel retrieval from multiple sources:
    - Semantic/Vector retrieval
    - Keyword-based (BM25) retrieval
    - Metadata-based filtering
    """
    
    def __init__(self):
        self.vector = VectorRetriever()
        self.bm25 = BM25Retriever()
        self.metadata = MetadataFilter()
        self.aggregator = RetrievalAggregator()

    async def retrieve(self, query: str, strategy: dict):
        """
        Parallel retrieval based on strategy:
        - strategy["vector"]: Enable semantic search
        - strategy["bm25"]: Enable keyword search
        - strategy["metadata_filter"]: Enable metadata filtering
        """
        tasks = []
        retrieval_sources = []
        
        # Parallel retrieval tasks
        if strategy.get("vector", True):
            tasks.append(self.vector.retrieve(query))
            retrieval_sources.append("vector")
        
        if strategy.get("bm25", False):
            tasks.append(self.bm25.retrieve(query))
            retrieval_sources.append("bm25")
        
        if strategy.get("metadata_filter", False):
            tasks.append(self.metadata.retrieve(query))
            retrieval_sources.append("metadata")
        
        # Execute all retrieval tasks in parallel
        results = await asyncio.gather(*tasks)
        
        # Collect results by source
        all_results = []
        for source, result in zip(retrieval_sources, results):
            all_results.extend(result)
        
        # Aggregate results
        aggregated = await self.aggregator.aggregate(all_results)
        
        return aggregated
