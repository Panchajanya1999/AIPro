# app/schemas/database.py

from typing import Optional

from pydantic import BaseModel, Field


class DatabaseStatsResponse(BaseModel):
    """Response model for database statistics"""

    standard_questions_count: int = Field(
        ..., description="Number of standard questions stored"
    )
    candidate_responses_count: int = Field(
        ..., description="Number of candidate responses stored"
    )
    storage_size_mb: float = Field(..., description="Approximate storage size in MB")
    collections: list[str] = Field(
        default_factory=list, description="Available collections"
    )


class SimilarResponseRequest(BaseModel):
    """Request to find similar responses"""

    response: str = Field(..., description="Response to find similarities for")
    min_grade: int = Field(8, ge=0, le=10, description="Minimum grade threshold")
    limit: int = Field(3, ge=1, le=10, description="Maximum results to return")


class SimilarResponseItem(BaseModel):
    """Single similar response item"""

    response: str
    grade: int
    candidate_id: str
    similarity_score: float = Field(..., ge=0, le=1)
    question: Optional[str] = None


class SimilarResponsesResponse(BaseModel):
    """Response with similar responses"""

    similar_responses: list[SimilarResponseItem]
    total_found: int
    min_grade_used: int


class SimilarCandidatesRequest(BaseModel):
    """Request to find similar candidates"""

    combined_responses: str = Field(
        ..., description="Combined text of all candidate responses"
    )
    limit: int = Field(3, ge=1, le=10, description="Maximum results to return")


class SimilarCandidateItem(BaseModel):
    """Single similar candidate item"""

    candidate_id: str
    candidate_name: Optional[str] = None
    similarity_score: float = Field(..., ge=0, le=1)
    average_grade: Optional[float] = None


class SimilarCandidatesResponse(BaseModel):
    """Response with similar candidates"""

    similar_candidates: list[SimilarCandidateItem]
    total_found: int


class StoreResponseRequest(BaseModel):
    """Request to store a candidate response"""

    question: str
    response: str
    grade: int = Field(..., ge=0, le=10)
    candidate_id: str


class StoreResponseResponse(BaseModel):
    """Response after storing response"""

    stored: bool
    candidate_id: str
    response_id: Optional[str] = None


class StoreQuestionsRequest(BaseModel):
    """Request to store questions in database"""

    job_title: str
    questions: list[str]


class StoreQuestionsResponse(BaseModel):
    """Response after storing questions"""

    stored_count: int
    job_title: str


class DatabaseHealthResponse(BaseModel):
    """Database health check response"""

    chromadb_status: str = Field(..., description="ChromaDB connection status")
    postgresql_status: Optional[str] = Field(
        None, description="PostgreSQL connection status"
    )
    collections_accessible: bool
    can_write: bool
    can_read: bool
    error_message: Optional[str] = None
