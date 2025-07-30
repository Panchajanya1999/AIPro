# db/models.py

import enum
import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import backref, relationship
from sqlalchemy.sql import func

Base = declarative_base()


# Enums
class SessionStatus(enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class SessionMode(enum.Enum):
    STANDARD = "standard"
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    CASE_STUDY = "case_study"
    CULTURE_FIT = "culture_fit"
    STRESS_TEST = "stress_test"


class ClientType(enum.Enum):
    TERMINAL = "terminal"
    API = "api"
    WEB = "web"


class QuestionType(enum.Enum):
    STANDARD = "standard"
    FOLLOW_UP = "follow_up"
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    SCENARIO = "scenario"


class RecommendationType(enum.Enum):
    STRONGLY_RECOMMEND = "strongly_recommend"
    RECOMMEND = "recommend"
    NEUTRAL = "neutral"
    NOT_RECOMMEND = "not_recommend"
    STRONGLY_NOT_RECOMMEND = "strongly_not_recommend"


# Models
class Organization(Base):
    """Organization model for multi-tenant support"""

    __tablename__ = "organizations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    settings = Column(JSON, default={})
    is_active = Column(Boolean, default=True)

    # Relationships
    job_descriptions = relationship("JobDescription", back_populates="organization")
    question_bank = relationship("QuestionBank", back_populates="organization")
    candidates = relationship("Candidate", back_populates="organization")


class JobDescription(Base):
    """Job descriptions for interviews"""

    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(
        UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True
    )
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    requirements = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_active = Column(Boolean, default=True)

    # Relationships
    organization = relationship("Organization", back_populates="job_descriptions")
    sessions = relationship("InterviewSession", back_populates="job_description")

    # Indexes
    __table_args__ = (
        Index("idx_job_descriptions_org_active", "organization_id", "is_active"),
    )


class Candidate(Base):
    """Candidates being interviewed"""

    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    unique_id = Column(
        String(36), nullable=False, unique=True, default=lambda: str(uuid.uuid4())
    )
    organization_id = Column(
        UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True
    )
    email = Column(String(255), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    phone = Column(String(50))
    resume_text = Column(Text)
    resume_file_path = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    meta_data = Column(JSON, default={})

    # Relationships
    organization = relationship("Organization", back_populates="candidates")
    sessions = relationship("InterviewSession", back_populates="candidate")
    similarities_as_candidate1 = relationship(
        "CandidateSimilarity",
        foreign_keys="CandidateSimilarity.candidate_id_1",
        back_populates="candidate1",
    )
    similarities_as_candidate2 = relationship(
        "CandidateSimilarity",
        foreign_keys="CandidateSimilarity.candidate_id_2",
        back_populates="candidate2",
    )

    # Indexes
    __table_args__ = (Index("idx_candidates_email", "email"),)


class InterviewSession(Base):
    """Interview sessions"""

    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    job_description_id = Column(
        Integer, ForeignKey("job_descriptions.id"), nullable=False
    )
    session_mode = Column(SQLEnum(SessionMode), default=SessionMode.STANDARD)
    status = Column(SQLEnum(SessionStatus), default=SessionStatus.PENDING)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    duration_seconds = Column(Integer)
    config = Column(JSON, default={})
    client_type = Column(SQLEnum(ClientType), default=ClientType.TERMINAL)
    liveness_check_passed = Column(Boolean, default=False)

    # Relationships
    candidate = relationship("Candidate", back_populates="sessions")
    job_description = relationship("JobDescription", back_populates="sessions")
    questions = relationship(
        "InterviewQuestion",
        back_populates="session",
        order_by="InterviewQuestion.question_number",
    )
    result = relationship("SessionResult", back_populates="session", uselist=False)

    # Indexes
    __table_args__ = (
        Index("idx_sessions_candidate_status", "candidate_id", "status"),
        Index("idx_sessions_status_date", "status", "started_at"),
    )

    @property
    def is_active(self) -> bool:
        return self.status == SessionStatus.IN_PROGRESS

    def calculate_duration(self) -> Optional[int]:
        """Calculate session duration in seconds"""
        if self.started_at and self.completed_at:
            # Ensure both are timezone-aware or both are naive
            start = (
                self.started_at.replace(tzinfo=None)
                if self.started_at.tzinfo
                else self.started_at
            )
            end = (
                self.completed_at.replace(tzinfo=None)
                if self.completed_at.tzinfo
                else self.completed_at
            )
            return int((end - start).total_seconds())
        return None


class InterviewQuestion(Base):
    """Questions asked during interviews"""

    __tablename__ = "interview_questions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(Integer, ForeignKey("interview_sessions.id"), nullable=False)
    question_number = Column(Integer, nullable=False)
    question_text = Column(Text, nullable=False)
    question_type = Column(SQLEnum(QuestionType), default=QuestionType.STANDARD)
    asked_at = Column(DateTime(timezone=True), server_default=func.now())
    response_window_seconds = Column(Integer)

    # Relationships
    session = relationship("InterviewSession", back_populates="questions")
    responses = relationship("CandidateResponse", back_populates="question")

    # Indexes
    __table_args__ = (
        UniqueConstraint(
            "session_id", "question_number", name="uq_session_question_number"
        ),
        Index("idx_questions_session_number", "session_id", "question_number"),
    )


class CandidateResponse(Base):
    """Candidate responses to questions"""

    __tablename__ = "candidate_responses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_id = Column(
        UUID(as_uuid=True), ForeignKey("interview_questions.id"), nullable=False
    )
    response_text = Column(Text)
    response_audio_path = Column(String(500))
    response_time_seconds = Column(Float)
    transcription_confidence = Column(Float)
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    is_follow_up = Column(Boolean, default=False)

    # Relationships
    question = relationship("InterviewQuestion", back_populates="responses")
    grade = relationship("ResponseGrade", back_populates="response", uselist=False)

    # Indexes
    __table_args__ = (
        Index("idx_responses_question_follow_up", "question_id", "is_follow_up"),
    )


class ResponseGrade(Base):
    """Grades for candidate responses"""

    __tablename__ = "response_grades"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    response_id = Column(
        UUID(as_uuid=True),
        ForeignKey("candidate_responses.id"),
        nullable=False,
        unique=True,
    )
    grade = Column(Integer, nullable=False)  # 0-10
    grading_criteria = Column(JSON, default={})
    feedback_text = Column(Text)
    graded_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    response = relationship("CandidateResponse", back_populates="grade")

    # Constraints
    __table_args__ = (Index("idx_grades_response", "response_id"),)


class SessionResult(Base):
    """Final results for interview sessions"""

    __tablename__ = "session_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(
        Integer, ForeignKey("interview_sessions.id"), nullable=False, unique=True
    )
    average_grade = Column(Float, nullable=False)
    total_score = Column(Integer)
    ai_feedback = Column(Text)
    strengths = Column(JSON, default=[])
    improvements = Column(JSON, default=[])
    recommendation = Column(SQLEnum(RecommendationType))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    session = relationship("InterviewSession", back_populates="result")

    # Indexes
    __table_args__ = (
        Index("idx_results_session", "session_id"),
        Index("idx_results_recommendation", "recommendation"),
    )


class QuestionBank(Base):
    """Bank of standard questions"""

    __tablename__ = "question_bank"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"))
    job_role = Column(String(255), nullable=False)
    question_text = Column(Text, nullable=False, unique=True)
    question_category = Column(String(100))
    difficulty_level = Column(Integer, default=5)  # 1-10
    usage_count = Column(Integer, default=0)
    average_score = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    is_active = Column(Boolean, default=True)

    # Relationships
    organization = relationship("Organization", back_populates="question_bank")

    # Indexes
    __table_args__ = (
        Index("idx_question_bank_role_category", "job_role", "question_category"),
        Index("idx_question_bank_difficulty", "difficulty_level"),
    )


class CandidateSimilarity(Base):
    """Similarity scores between candidates"""

    __tablename__ = "candidate_similarities"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    candidate_id_1 = Column(
        Integer,
        ForeignKey("candidates.id"),
        nullable=False,  # Changed from UUID to Integer
    )
    candidate_id_2 = Column(
        Integer,
        ForeignKey("candidates.id"),
        nullable=False,  # Changed from UUID to Integer
    )
    similarity_score = Column(Float, nullable=False)
    calculated_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    candidate1 = relationship(
        "Candidate",
        foreign_keys=[candidate_id_1],
        back_populates="similarities_as_candidate1",
    )
    candidate2 = relationship(
        "Candidate",
        foreign_keys=[candidate_id_2],
        back_populates="similarities_as_candidate2",
    )

    # Constraints
    __table_args__ = (
        UniqueConstraint("candidate_id_1", "candidate_id_2", name="uq_candidate_pair"),
        Index("idx_similarities_candidates", "candidate_id_1", "candidate_id_2"),
        Index("idx_similarities_score", "similarity_score"),
    )
