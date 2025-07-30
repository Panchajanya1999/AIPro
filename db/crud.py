# db/crud.py

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import and_, desc, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import (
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

# Organization CRUD


def create_organization(
    session: Session, name: str, settings: Optional[dict] = None
) -> Organization:
    """Create a new organization"""
    org = Organization(name=name, settings=settings or {})
    session.add(org)
    session.flush()
    return org


def get_organization_by_name(session: Session, name: str) -> Optional[Organization]:
    """Get organization by name"""
    return session.query(Organization).filter(Organization.name == name).first()


# Candidate CRUD


def create_candidate(
    session: Session,
    email: str,
    name: str,
    phone: Optional[str] = None,
    resume_text: Optional[str] = None,
    resume_file_path: Optional[str] = None,
    meta_data: Optional[dict] = None,
    organization_id: Optional[uuid.UUID] = None,
    unique_id: Optional[str] = None,
) -> Candidate:
    """Create a new candidate or return existing one"""
    # Check if candidate already exists
    existing = session.query(Candidate).filter(Candidate.email == email).first()

    if existing:
        # Update existing candidate info
        existing.name = name
        if phone:
            existing.phone = phone
        if resume_text:
            existing.resume_text = resume_text
        if resume_file_path:
            existing.resume_file_path = resume_file_path
        if meta_data:
            existing.meta_data = meta_data
        if organization_id:
            existing.organization_id = organization_id
        if unique_id:
            existing.unique_id = unique_id
        session.flush()
        return existing

    # Create new candidate
    candidate = Candidate(
        email=email,
        name=name,
        phone=phone,
        resume_text=resume_text,
        resume_file_path=resume_file_path,
        meta_data=meta_data or {},
        organization_id=organization_id,
        unique_id=unique_id if unique_id else str(uuid.uuid4()),
    )
    session.add(candidate)
    session.flush()
    return candidate


def get_candidate_by_email(session: Session, email: str) -> Optional[Candidate]:
    """Get candidate by email"""
    return session.query(Candidate).filter(Candidate.email == email).first()


def get_candidate_by_id(
    session: Session, candidate_id: int
) -> Optional[Candidate]:
    """Get candidate by ID"""
    return session.query(Candidate).filter(Candidate.id == candidate_id).first()


def get_candidate_by_unique_id(
    session: Session, unique_id: str
) -> Optional[Candidate]:
    """Get candidate by unique ID"""
    return session.query(Candidate).filter(Candidate.unique_id == unique_id).first()


# Job Description CRUD


def create_job_description(
    session: Session,
    organization_id: uuid.UUID,
    title: str,
    content: str,
    requirements: Optional[dict] = None,
) -> JobDescription:
    """Create a new job description"""
    jd = JobDescription(
        organization_id=organization_id,
        title=title,
        content=content,
        requirements=requirements or {},
    )
    session.add(jd)
    session.flush()
    return jd


def get_active_job_descriptions(
    session: Session, organization_id: uuid.UUID
) -> list[JobDescription]:
    """Get all active job descriptions for an organization"""
    return (
        session.query(JobDescription)
        .filter(
            and_(
                JobDescription.organization_id == organization_id,
                JobDescription.is_active,
            )
        )
        .all()
    )


# Interview Session CRUD


def create_interview_session(
    session: Session,
    candidate_id: int,
    job_description_id: int,
    session_mode: SessionMode = SessionMode.STANDARD,
    client_type: ClientType = ClientType.TERMINAL,
    config: Optional[dict] = None,
    liveness_check_passed: bool = False,
) -> InterviewSession:
    """Create a new interview session"""
    interview_session = InterviewSession(
        candidate_id=candidate_id,
        job_description_id=job_description_id,
        session_mode=session_mode,
        client_type=client_type,
        config=config or {},
        status=SessionStatus.PENDING,
        liveness_check_passed=liveness_check_passed,
    )
    session.add(interview_session)
    session.flush()
    return interview_session


def get_session_by_id(
    session: Session, session_id: int
) -> Optional[InterviewSession]:
    """Get interview session by ID"""
    return (
        session.query(InterviewSession)
        .filter(InterviewSession.id == session_id)
        .first()
    )


def update_session_status(
    session: Session,
    session_id: int,
    status: SessionStatus,
    completed_at: Optional[datetime] = None,
) -> Optional[InterviewSession]:
    """Update interview session status"""
    interview_session = get_session_by_id(session, session_id)
    if interview_session:
        interview_session.status = status
        if status == SessionStatus.IN_PROGRESS and not interview_session.started_at:
            interview_session.started_at = datetime.now(
                timezone.utc
            )  # Use UTC timezone
        elif status in [
            SessionStatus.COMPLETED,
            SessionStatus.CANCELLED,
            SessionStatus.FAILED,
        ]:
            interview_session.completed_at = completed_at or datetime.now(
                timezone.utc
            )  # Use UTC timezone
            interview_session.duration_seconds = interview_session.calculate_duration()
        session.flush()
    return interview_session


def update_liveness_check_status(
    session: Session, session_id: int, passed: bool
) -> Optional[InterviewSession]:
    """Update the liveness check status for a session."""
    interview_session = get_session_by_id(session, session_id)
    if interview_session:
        interview_session.liveness_check_passed = passed
        session.flush()
    return interview_session


def get_active_sessions(session: Session) -> list[InterviewSession]:
    """Get all active interview sessions"""
    return (
        session.query(InterviewSession)
        .filter(InterviewSession.status == SessionStatus.IN_PROGRESS)
        .all()
    )


def get_all_sessions(
    session: Session,
    limit: Optional[int] = None,
    offset: int = 0,
    status: Optional[SessionStatus] = None,
) -> list[InterviewSession]:
    """Get all interview sessions with optional filtering and pagination"""
    query = session.query(InterviewSession).join(Candidate).join(JobDescription)

    if status:
        query = query.filter(InterviewSession.status == status)

    # Order by most recent first (use started_at or id as proxy for creation time)
    query = query.order_by(InterviewSession.started_at.desc().nullslast())

    if offset:
        query = query.offset(offset)

    if limit:
        query = query.limit(limit)

    return query.all()


# Question CRUD


def create_question(
    session: Session,
    session_id: int,
    question_number: int,
    question_text: str,
    question_type: QuestionType = QuestionType.STANDARD,
    response_window_seconds: Optional[int] = None,
) -> InterviewQuestion:
    """Create a new interview question"""
    question = InterviewQuestion(
        session_id=session_id,
        question_number=question_number,
        question_text=question_text,
        question_type=question_type,
        response_window_seconds=response_window_seconds,
    )
    session.add(question)
    session.flush()
    return question


def get_session_questions(
    session: Session, session_id: int
) -> list[InterviewQuestion]:
    """Get all questions for a session"""
    return (
        session.query(InterviewQuestion)
        .filter(InterviewQuestion.session_id == session_id)
        .order_by(InterviewQuestion.question_number)
        .all()
    )


# Response CRUD


def create_response(
    session: Session,
    question_id: uuid.UUID,
    response_text: Optional[str] = None,
    response_audio_path: Optional[str] = None,
    response_time_seconds: Optional[float] = None,
    transcription_confidence: Optional[float] = None,
    is_follow_up: bool = False,
) -> CandidateResponse:
    """Create a candidate response"""
    response = CandidateResponse(
        question_id=question_id,
        response_text=response_text,
        response_audio_path=response_audio_path,
        response_time_seconds=response_time_seconds,
        transcription_confidence=transcription_confidence,
        is_follow_up=is_follow_up,
    )
    session.add(response)
    session.flush()
    return response


def get_question_responses(
    session: Session, question_id: uuid.UUID
) -> list[CandidateResponse]:
    """Get all responses for a question"""
    return (
        session.query(CandidateResponse)
        .filter(CandidateResponse.question_id == question_id)
        .all()
    )


# Grade CRUD


def create_grade(
    session: Session,
    response_id: uuid.UUID,
    grade: int,
    grading_criteria: Optional[dict] = None,
    feedback_text: Optional[str] = None,
) -> ResponseGrade:
    """Create a grade for a response"""
    response_grade = ResponseGrade(
        response_id=response_id,
        grade=grade,
        grading_criteria=grading_criteria or {},
        feedback_text=feedback_text,
    )
    session.add(response_grade)
    session.flush()
    return response_grade


def get_session_grades(session: Session, session_id: int) -> list[ResponseGrade]:
    """Get all grades for a session"""
    return (
        session.query(ResponseGrade)
        .join(CandidateResponse)
        .join(InterviewQuestion)
        .filter(InterviewQuestion.session_id == session_id)
        .all()
    )


# Session Result CRUD


def create_session_result(
    session: Session,
    session_id: int,
    average_grade: float,
    total_score: Optional[int] = None,
    ai_feedback: Optional[str] = None,
    strengths: Optional[list] = None,
    improvements: Optional[list] = None,
    recommendation: RecommendationType = None,
) -> SessionResult:
    """Create session result"""
    result = SessionResult(
        session_id=session_id,
        average_grade=average_grade,
        total_score=total_score,
        ai_feedback=ai_feedback,
        strengths=strengths or [],
        improvements=improvements or [],
        recommendation=recommendation,
    )
    session.add(result)
    session.flush()
    return result


def get_session_result(
    session: Session, session_id: uuid.UUID
) -> Optional[SessionResult]:
    """Get result for a session"""
    return (
        session.query(SessionResult)
        .filter(SessionResult.session_id == session_id)
        .first()
    )


# Question Bank CRUD


def add_to_question_bank(
    session: Session,
    job_role: str,
    question_text: str,
    organization_id: Optional[uuid.UUID] = None,
    question_category: Optional[str] = None,
    difficulty_level: int = 5,
) -> QuestionBank:
    """Add a question to the question bank"""
    # Check if question already exists
    existing = (
        session.query(QuestionBank)
        .filter(QuestionBank.question_text == question_text)
        .first()
    )

    if existing:
        existing.usage_count += 1
        return existing

    question = QuestionBank(
        organization_id=organization_id,
        job_role=job_role,
        question_text=question_text,
        question_category=question_category,
        difficulty_level=difficulty_level,
        usage_count=1,
    )
    session.add(question)
    session.flush()
    return question


def get_questions_from_bank(
    session: Session,
    job_role: str,
    limit: int = 10,
    organization_id: Optional[uuid.UUID] = None,
) -> list[QuestionBank]:
    """Get questions from the bank for a specific job role"""
    query = session.query(QuestionBank).filter(
        and_(QuestionBank.job_role == job_role, QuestionBank.is_active)
    )

    if organization_id:
        query = query.filter(
            or_(
                QuestionBank.organization_id == organization_id,
                QuestionBank.organization_id is None,
            )
        )

    return query.order_by(desc(QuestionBank.usage_count)).limit(limit).all()


# Similarity CRUD


def create_candidate_similarity(
    session: Session,
    candidate_id_1: int,
    candidate_id_2: int,
    similarity_score: float,
) -> CandidateSimilarity:
    """Create or update candidate similarity"""
    # Ensure consistent ordering
    if candidate_id_1 > candidate_id_2:
        candidate_id_1, candidate_id_2 = candidate_id_2, candidate_id_1

    # Check if already exists
    existing = (
        session.query(CandidateSimilarity)
        .filter(
            and_(
                CandidateSimilarity.candidate_id_1 == candidate_id_1,
                CandidateSimilarity.candidate_id_2 == candidate_id_2,
            )
        )
        .first()
    )

    if existing:
        existing.similarity_score = similarity_score
        existing.calculated_at = datetime.now(timezone.utc)  # Use UTC timezone
        return existing

    similarity = CandidateSimilarity(
        candidate_id_1=candidate_id_1,
        candidate_id_2=candidate_id_2,
        similarity_score=similarity_score,
    )
    session.add(similarity)
    session.flush()
    return similarity


def get_similar_candidates(
    session: Session, candidate_id: int, min_score: float = 0.7, limit: int = 5
) -> list[dict[str, Any]]:
    """Get similar candidates"""
    similarities = (
        session.query(CandidateSimilarity, Candidate)
        .join(
            Candidate,
            or_(
                and_(
                    CandidateSimilarity.candidate_id_1 == candidate_id,
                    CandidateSimilarity.candidate_id_2 == Candidate.id,
                ),
                and_(
                    CandidateSimilarity.candidate_id_2 == candidate_id,
                    CandidateSimilarity.candidate_id_1 == Candidate.id,
                ),
            ),
        )
        .filter(CandidateSimilarity.similarity_score >= min_score)
        .order_by(desc(CandidateSimilarity.similarity_score))
        .limit(limit)
        .all()
    )

    return [
        {"candidate": candidate, "similarity_score": similarity.similarity_score}
        for similarity, candidate in similarities
    ]
