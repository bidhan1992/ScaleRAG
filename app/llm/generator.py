from openai import AsyncOpenAI
from ..config import OPENAI_API_KEY
from .llm_router import LLMRouter

class Generator:
    def __init__(self):
        self.router = LLMRouter()
        self.client = None
    
    def _get_client(self):
        """Lazy load OpenAI client only when needed."""
        if self.client is None:
            if not OPENAI_API_KEY:
                raise ValueError(
                    "OPENAI_API_KEY not set. Please set it in .env or environment variables."
                )
            self.client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        return self.client

    def _build_prompt(self, query, context, query_analysis=None):
        query_analysis = query_analysis or {}
        clarification_instruction = ""
        if query_analysis.get("clarification_prompt_required"):
            previous_query = query_analysis.get("matched_previous_query")
            clarification_instruction = (
                "The user appears to be retrying or reformulating a similar question. "
                "Be more explicit, structured, and clarifying than before. "
                "If the context is insufficient, acknowledge the limitation clearly instead of guessing.\n"
            )
            if previous_query:
                clarification_instruction += f"Previous similar query: {previous_query}\n"

        return f"""
Answer the question using only the provided context.
{clarification_instruction}Context:
{context}
Question:
{query}
"""

    async def generate(self, query, context, query_analysis):
        """Generate answer using LLM."""
        try:
            client = self._get_client()
            model = await self.router.select_model(query_analysis)
            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": self._build_prompt(query, context, query_analysis)
                    }
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            # Return a mock response for testing without API key
            if "OPENAI_API_KEY" in str(e) or not OPENAI_API_KEY:
                return f"[Mock Response] Generated answer for: {query[:50]}..."
            raise

    async def stream_generate(self, query, context, query_analysis):
        """Stream answer tokens/chunks using LLM streaming."""
        try:
            client = self._get_client()
            model = await self.router.select_model(query_analysis)
            stream = await client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": self._build_prompt(query, context, query_analysis)
                    }
                ],
                stream=True
            )

            async for chunk in stream:
                delta = chunk.choices[0].delta
                content = getattr(delta, "content", None)
                if content:
                    yield content
        except Exception as e:
            if "OPENAI_API_KEY" in str(e) or not OPENAI_API_KEY:
                mock_response = f"[Mock Response] Generated answer for: {query[:50]}..."
                for token in mock_response.split():
                    yield token + " "
                return
            raise
