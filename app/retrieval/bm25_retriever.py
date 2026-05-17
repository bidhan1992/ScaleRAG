class BM25Retriever:
    async def retrieve(self, query: str):
        return [
            {
                "content": "BM25 keyword result",
                "score": 0.84,
                "source": "opensearch"
            }
        ]
