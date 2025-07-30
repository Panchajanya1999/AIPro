# app/schemas/database.py

from datetime import datetime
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


class SessionListItem(BaseModel):
    """Single session item in list"""

    session_id: str = Field(..., description="Session UUID")
    candidate_id: str = Field(..., description="Candidate UUID")
    candidate_unique_id: Optional[str] = Field(
        None, description="Candidate unique identifier"
    )
    candidate_name: str = Field(..., description="Candidate name")
    candidate_email: str = Field(..., description="Candidate email")
    job_title: str = Field(..., description="Job position title")
    status: str = Field(..., description="Session status")
    session_mode: str = Field(..., description="Session mode")
    started_at: Optional[datetime] = Field(None, description="Session start time")
    completed_at: Optional[datetime] = Field(
        None, description="Session completion time"
    )
    duration_seconds: Optional[int] = Field(
        None, description="Session duration in seconds"
    )
    client_type: str = Field(..., description="Client type used")


class SessionListRequest(BaseModel):
    """Request parameters for listing sessions"""

    limit: Optional[int] = Field(
        50, ge=1, le=200, description="Maximum results to return"
    )
    offset: int = Field(0, ge=0, description="Offset for pagination")
    status: Optional[str] = Field(None, description="Filter by session status")


class SessionListResponse(BaseModel):
    """Response with list of sessions"""

    sessions: list[SessionListItem]
    total_count: int = Field(..., description="Total number of sessions")
    limit: int
    offset: int
