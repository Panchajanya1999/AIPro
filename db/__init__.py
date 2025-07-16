# db/__init__.py

"""
Database package for AIPPro Interview System
Handles PostgreSQL database operations
"""

from .crud import (
    create_candidate,
    create_grade,
    create_interview_session,
    create_job_description,
    create_organization,
    create_question,
    create_response,
    get_active_sessions,
    get_all_sessions,
    get_candidate_by_email,
    get_session_by_id,
    update_session_status,
)
from .database import DatabaseConnection, get_db, get_session, init_db
from .models import (
    Base,
    Candidate,
    CandidateResponse,
    CandidateSimilarity,
    ClientType,
    InterviewQuestion,
    InterviewSession,
    JobDescription,
    Organization,
    QuestionBank,
    QuestionType,
    RecommendationType,
    ResponseGrade,
    SessionMode,
    SessionResult,
    SessionStatus,
)

__all__ = [
    # Models
    "Base",
    "Candidate",
    "CandidateResponse",
    "CandidateSimilarity",
    # Enums
    "ClientType",
    # Database connection
    "DatabaseConnection",
    "InterviewQuestion",
    "InterviewSession",
    "JobDescription",
    "Organization",
    "QuestionBank",
    "QuestionType",
    "RecommendationType",
    "ResponseGrade",
    "SessionMode",
    "SessionResult",
    "SessionStatus",
    # CRUD operations
    "create_candidate",
    "create_grade",
    "create_interview_session",
    "create_job_description",
    "create_organization",
    "create_question",
    "create_response",
    "get_active_sessions",
    "get_all_sessions",
    "get_candidate_by_email",
    "get_db",
    "get_session",
    "get_session_by_id",
    "init_db",
    "update_session_status",
]
