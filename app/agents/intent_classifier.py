from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

class IntentClassifier:
    """
    Classifies query intent into categories:
    - factual: Asking for specific facts or definitions
    - analytical: Comparing, analyzing, or explaining complex topics
    - multi_hop: Multi-step reasoning required
    - conversational: General conversation
    """
    
    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self.intent_examples = {
            "factual": [
                "What is Redis?",
                "Explain vector databases",
                "What is RAG?",
                "Define semantic search",
                "How does BM25 work?"
            ],
            "analytical": [
                "Compare OpenSearch and Pinecone",
                "Analyze scalability tradeoffs",
                "Explain enterprise retrieval bottlenecks",
                "Why is reranking important?",
                "What are the benefits of hybrid retrieval?"
            ],
            "multi_hop": [
                "How does retrieval impact hallucination?",
                "Explain reranking and grounding together",
                "What's the relationship between embeddings and semantic similarity?",
                "How do caching and performance relate?"
            ],
            "conversational": [
                "Hi, how are you?",
                "Tell me about yourself",
                "What can you help with?",
                "Let's chat"
            ]
        }
        
        self.intent_embeddings = {}
        for intent, examples in self.intent_examples.items():
            embeddings = self.model.encode(examples)
            self.intent_embeddings[intent] = np.mean(embeddings, axis=0)

    async def classify(self, query: str):
        """
        Classify query intent and return confidence score.
        Low confidence (<0.70) means intent-specific agent routing should be used.
        """
        query_embedding = self.model.encode([query])[0]
        scores = {}
        
        for intent, embedding in self.intent_embeddings.items():
            similarity = cosine_similarity([query_embedding], [embedding])[0][0]
            scores[intent] = float(similarity)
        
        best_intent = max(scores, key=scores.get)
        confidence = scores[best_intent]
        
        return {
            "intent": best_intent,
            "confidence": confidence,
            "all_scores": scores
        }
