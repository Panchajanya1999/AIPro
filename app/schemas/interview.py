# app/schemas/interview.py

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class InterviewMode(str, Enum):
    """Interview mode options"""

    friendly = "friendly"
    normal = "normal"
    challenging = "challenging"
    intimidating = "intimidating"


class InterviewPrepareRequest(BaseModel):
    """Request model for preparing an interview"""

    job_description: str = Field(..., min_length=50, description="Job description text")
    resume: str = Field(
        ..., min_length=100, description="Resume content (text or base64 PDF)"
    )

    @field_validator("job_description")
    @classmethod
    def validate_job_description(cls, v):
        if len(v) > 50000:
            raise ValueError("Job description too long (max 50000 characters)")
        return v

    @field_validator("resume")
    @classmethod
    def validate_resume(cls, v):
        if len(v) > 100000:
            raise ValueError("Resume too long (max 100000 characters)")
        return v


class InterviewPrepareResponse(BaseModel):
    """Response model for interview preparation"""

    session_id: str
    candidate_name: str
    candidate_email: Optional[str] = ""
    job_title: str
    questions: list[str]
    num_questions: int
    interview_mode: str


class InterviewStartRequest(BaseModel):
    """Request model for starting an interview"""

    interview_mode: InterviewMode = Field(
        InterviewMode.normal, description="Interview tone/mode"
    )
    multi_voice: bool = Field(True, description="Enable multi-voice panel")


class InterviewStartResponse(BaseModel):
    """Response model for starting interview"""

    status: str
    message: str
    panel_introduced: bool


class AudioSubmissionResponse(BaseModel):
    """Response model for audio submission"""

    question_number: int
    transcription: str
    follow_up_question: Optional[str] = None
    grade: int = Field(..., ge=0, le=10)
    response_time_seconds: float


class InterviewResultsResponse(BaseModel):
    """Response model for interview results"""

    session_id: str
    candidate_name: str
    job_title: str
    average_grade: float = Field(..., ge=0, le=10)
    total_questions: int
    questions_asked: int
    response_times: list[float]
    average_response_time: float
    transcript: str
    overall_comment: str
    similar_candidates: list[str]
    session_duration_seconds: float
    saved_paths: dict[str, str]
    question_response_pairs: list[dict[str, Any]]


class InterviewQuestionResponse(BaseModel):
    """Single question with response and grade"""

    question_number: int
    question: str
    response: str
    follow_ups: list[dict[str, str]]  # List of {"question": "...", "response": "..."}
    grade: int


class SessionSummaryResponse(BaseModel):
    """Summary of an interview session"""

    session_id: str
    candidate_name: Optional[str]
    job_title: Optional[str]
    questions_asked: int
    total_questions: int
    current_average_grade: float
    session_active: bool
    created_at: Optional[datetime] = None


class ActiveSessionsResponse(BaseModel):
    """Response model for active sessions list"""

    active_sessions: dict[str, SessionSummaryResponse]
    total_active: int
    max_allowed: int


class InterviewTranscriptResponse(BaseModel):
    """Detailed transcript with all Q&As"""

    session_id: str
    candidate_info: dict[str, str]
    questions_and_responses: list[InterviewQuestionResponse]
    summary: dict[str, Any]


# File upload schemas
class FileUploadResponse(BaseModel):
    """Response after file upload"""

    filename: str
    size_bytes: int
    file_path: str
    mime_type: Optional[str] = None


class JobDescriptionUploadResponse(BaseModel):
    """Response for JD upload"""

    job_title: str
    content_preview: str
    word_count: int


class ResumeUploadResponse(BaseModel):
    """Response for resume upload"""

    candidate_name: str
    content_preview: str
    word_count: int
    file_type: str
