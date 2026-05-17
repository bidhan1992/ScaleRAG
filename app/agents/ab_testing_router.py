import random

class ABTestingRouter:
    def assign_variant(self, session_id: str):
        variants = ["A", "B"]
        selected_variant = random.choice(variants)
        if selected_variant == "A":
            return {
                "retrieval": "hybrid",
                "reranker": "cross_encoder"
            }
        return {
            "retrieval": "vector_only",
            "reranker": "disabled"
        }
