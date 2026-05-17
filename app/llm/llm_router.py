class LLMRouter:
    async def select_model(self, query_analysis):
        if query_analysis.get("repeat_query_signal"):
            return "gpt-4"
        if query_analysis["complexity"] == "high":
            return "gpt-4"
        return "gpt-3.5"
