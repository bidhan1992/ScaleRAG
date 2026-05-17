from pydantic import BaseModel
from typing import List, Optional

class QueryRequest(BaseModel):
    query: str
    session_id: Optional[str] = None

class RetrievedDocument(BaseModel):
    content: str
    score: float
    source: str

class FinalResponse(BaseModel):
    answer: str
    grounding_score: float
    confidence_score: float
    retrieved_docs: List[RetrievedDocument]
