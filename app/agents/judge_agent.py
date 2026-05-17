class JudgeAgent:
    async def evaluate(self, answer, context):
        confidence_score = 0.92
        hallucination_risk = 0.08
        return {
            "confidence_score": confidence_score,
            "hallucination_risk": hallucination_risk
        }
