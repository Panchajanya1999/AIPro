# db/__init__.py

"""
Database package for AIPPro Interview System
Handles PostgreSQL database operations
"""

from .database import DatabaseConnection, get_db, init_db, get_session
from .models import (
    Base,
    Organization,
    JobDescription,
    Candidate,
    InterviewSession,
    InterviewQuestion,
    CandidateResponse,
    ResponseGrade,
    SessionResult,
    QuestionBank,
    CandidateSimilarity,
    SessionStatus,
    SessionMode,
    ClientType,
    QuestionType,
    RecommendationType
)
from .crud import (
    create_organization,
    create_candidate,
    create_job_description,
    create_interview_session,
    create_question,
    create_response,
    create_grade,
    update_session_status,
    get_session_by_id,
    get_candidate_by_email,
    get_active_sessions
)

__all__ = [
    # Database connection
    'DatabaseConnection',
    'get_db',
    'init_db',
    'get_session',
    
    # Models
    'Base',
    'Organization',
    'JobDescription', 
    'Candidate',
    'InterviewSession',
    'InterviewQuestion',
    'CandidateResponse',
    'ResponseGrade',
    'SessionResult',
    'QuestionBank',
    'CandidateSimilarity',
    
    # Enums
    'SessionStatus',
    'SessionMode',
    'ClientType',
    'QuestionType',
    'RecommendationType',
    
    # CRUD operations
    'create_organization',
    'create_candidate',
    'create_job_description',
    'create_interview_session',
    'create_question',
    'create_response',
    'create_grade',
    'update_session_status',
    'get_session_by_id',
    'get_candidate_by_email',
    'get_active_sessions'
]
