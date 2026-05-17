def compute_quality_score(grounding_score, hallucination_risk):
    return grounding_score * (1 - hallucination_risk)
