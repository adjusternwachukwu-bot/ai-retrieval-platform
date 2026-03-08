from pydantic import BaseModel, Field
from typing import Optional


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="User question")
    top_k: int = Field(default=3, ge=1, le=10, description="Number of documents to retrieve")


class DocumentInput(BaseModel):
    content: str = Field(..., min_length=1, max_length=50000, description="Document text")
    metadata: dict = Field(default_factory=dict, description="Optional metadata")


class RetrievedDocument(BaseModel):
    content: str
    score: float
    metadata: dict


class QueryResponse(BaseModel):
    answer: str
    sources: list[RetrievedDocument]
    model: str
    tokens_used: Optional[int] = None


class IngestResponse(BaseModel):
    document_id: str
    chunks: int
    message: str


class HealthResponse(BaseModel):
    status: str
    llm: str
    vectordb: str
    version: str
