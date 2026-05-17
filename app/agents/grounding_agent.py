class GroundingAgent:
    async def validate(self, answer, context):
        overlap = len(set(answer.split()) & set(context.split()))
        grounding_score = min(overlap / 20, 1.0)
        return {
            "grounding_score": grounding_score
        }
