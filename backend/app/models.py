"""Pydantic request and response models for the FastAPI backend."""

from typing import Literal, Optional, Any
from pydantic import BaseModel, Field, field_validator


RoleType = Literal["employee", "it_staff", "security_admin"]
RetrievalMode = Literal["dense", "bm25", "hybrid"]
ProviderType = Literal["azure", "openai", "groq", "gemini", "anthropic"]


class CustomLLMConfig(BaseModel):
    """Optional user-supplied LLM provider configuration from the frontend."""

    provider: ProviderType = Field(default="azure")
    api_key: Optional[str] = Field(default=None, description="User-supplied API key (overrides default)")
    model: Optional[str] = Field(default=None, description="Model name for the selected provider")
    azure_endpoint: Optional[str] = Field(default=None, description="Optional custom Azure OpenAI endpoint")
    azure_api_version: Optional[str] = Field(default="v1", description="Azure OpenAI API version")


class AskRequest(BaseModel):
    """Request schema for POST /ask."""

    question: str = Field(..., min_length=1, max_length=2000)
    retrieval_mode: RetrievalMode = Field(default="hybrid")
    top_k: int = Field(default=5, ge=1, le=15)
    min_score: float = Field(default=0.25, ge=0.0, le=1.0)
    category_filter: Optional[str] = Field(default=None)
    source_filter: Optional[str] = Field(default=None)
    role: RoleType = Field(default="employee")
    llm_config: Optional[CustomLLMConfig] = Field(default=None)

    @field_validator("question")
    @classmethod
    def validate_question_not_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Question cannot be empty or whitespace only.")
        if len(cleaned) < 3:
            raise ValueError("Question is too short. Please provide at least 3 characters.")
        return cleaned


class CitationItem(BaseModel):
    """Chunk-level citation returned with an answer."""

    label: str
    chunk_id: str
    source: str
    category: str
    version: str
    effective_date: str
    access_level: str
    status: str
    score: float
    snippet: str


class AskResponse(BaseModel):
    """Response schema for POST /ask."""

    answer: str
    abstained: bool
    abstention_reason: Optional[str] = None
    citations: list[CitationItem] = Field(default_factory=list)
    citation_valid: bool = True
    invalid_citations: list[str] = Field(default_factory=list)
    retrieval_mode: RetrievalMode
    role: RoleType
    provider_used: str
    model_used: str
    latency_ms: float
    security_blocked: bool = False
    security_reason: Optional[str] = None
    retrieved_count: int = 0


class SourceDocumentInfo(BaseModel):
    """Metadata summary for an authorized document."""

    source: str
    category: str
    version: str
    effective_date: str
    access_level: str
    status: str
    format: str
    chunk_count: int
    title: Optional[str] = None


class SourcesResponse(BaseModel):
    """Response schema for GET /sources."""

    role: RoleType
    total_authorized: int
    sources: list[SourceDocumentInfo]


class UploadResponse(BaseModel):
    """Response schema for POST /upload."""

    filename: str
    status: str
    chunks_added: int
    skipped_unchanged: bool
    message: str


class HealthResponse(BaseModel):
    """Response schema for GET /health."""

    status: str
    version: str
    default_provider: str
    default_chat_model: str
    default_embed_model: str
    indexed_documents: int
    indexed_chunks: int
    vector_store_ready: bool


class MetricsResponse(BaseModel):
    """Response schema for GET /metrics."""

    status: str
    data: dict[str, Any]
