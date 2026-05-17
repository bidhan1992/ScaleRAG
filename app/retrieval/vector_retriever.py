class VectorRetriever:
    async def retrieve(self, query: str):
        return [
            {
                "content": "Vector retrieval result",
                "score": 0.91,
                "source": "vector_db"
            }
        ]
