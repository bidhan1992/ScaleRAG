class ContextOptimizerAgent:
    async def optimize(self, documents):
        optimized_context = "\n".join([
            doc["content"]
            for doc in documents[:5]
        ])
        return optimized_context
