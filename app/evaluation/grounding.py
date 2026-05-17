def compute_grounding_score(similarity_scores):
    if not similarity_scores:
        return 0
    return sum(similarity_scores) / len(similarity_scores)
