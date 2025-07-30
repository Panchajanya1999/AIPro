# system/db_integration.py

"""
Database integration for the interview system
Provides hooks to save interview data to PostgreSQL
"""

import logging
import os
import re
import uuid
from datetime import datetime
from typing import Any, Optional

from dotenv import load_dotenv

from db import get_session
from db.crud import (
    add_to_question_bank,
    create_candidate,
    create_candidate_similarity,
    create_grade,
    create_interview_session,
    create_job_description,
    create_organization,
    create_question,
    create_response,
    create_session_result,
    get_organization_by_name,
    get_questions_from_bank,
    update_liveness_check_status,
    update_session_status,
)
from db.crud import get_similar_candidates as db_get_similar_candidates
from db.models import (
    ClientType,
    QuestionType,
    RecommendationType,
    SessionMode,
    SessionStatus,
)

# Load environment variables
load_dotenv()

# Organization configuration from environment
DEFAULT_ORG_NAME = os.getenv("DEFAULT_ORG_NAME", "Default Organization")
DEFAULT_ORG_DESCRIPTION = os.getenv(
    "DEFAULT_ORG_DESCRIPTION", "Default organization for AIPPro"
)
# Email configuration from environment
DEFAULT_EMAIL_DOMAIN = os.getenv("DEFAULT_EMAIL_DOMAIN", "interview.local")

logger = logging.getLogger(__name__)


class DatabaseIntegration:
    """Integrates the interview system with PostgreSQL database"""

    def __init__(self, client_type: ClientType = ClientType.TERMINAL):
        """Initialize database integration

        Args:
            client_type: Type of client (terminal, api, web)
        """
        self.client_type = client_type
        self.current_session_id = None
        self.current_org_id = None
        self.current_candidate_id = None
        self.current_jd_id = None
        self.question_map = {}  # Maps question numbers to database IDs

        # Initialize default organization
        self._init_default_org()

    def _init_default_org(self):
        """Initialize or get default organization"""
        try:
            with get_session() as session:
                org = get_organization_by_name(session, DEFAULT_ORG_NAME)
                if not org:
                    org = create_organization(
                        session,
                        DEFAULT_ORG_NAME,
                        {"description": DEFAULT_ORG_DESCRIPTION},
                    )
                # Ensure org_id is a UUID (handle legacy integer IDs)
                if isinstance(org.id, int):
                    # For legacy integer IDs, we need to handle them specially
                    # For now, we'll skip adding to question bank if org ID is integer
                    self.current_org_id = None
                    logger.warning(
                        f"Organization {org.name} has integer ID {org.id}, skipping question bank operations"
                    )
                else:
                    self.current_org_id = org.id
                logger.info(f"Using organization: {org.name}")
        except Exception as e:
            logger.error(f"Failed to initialize organization: {e}")

    def start_interview_session(
        self,
        candidate_name: str,
        candidate_email: str,
        job_title: str,
        jd_content: str,
        resume_text: str,
        resume_path: Optional[str] = None,
        session_mode: str = "standard",
        config: Optional[dict[str, Any]] = None,
        candidate_unique_id: Optional[str] = None,
    ) -> Optional[str]:
        """Start a new interview session in the database

        Returns:
            Session ID if successful, None otherwise
        """
        try:
            with get_session() as session:
                # Clean candidate name - remove newlines and extra whitespace
                candidate_name = re.sub(
                    r"\s+", " ", candidate_name.replace("\n", " ").replace("\r", " ")
                ).strip()

                # Validate candidate name - don't allow email addresses as names
                if "@" in candidate_name:
                    self.logger.warning(
                        f"Candidate name contains '@' symbol, using 'Unknown Candidate': {candidate_name}"
                    )
                    candidate_name = "Unknown Candidate"

                # Create or get candidate
                if not candidate_email:
                    # Generate email from name for terminal sessions
                    candidate_email = f"{candidate_name.lower().replace(' ', '.')}@{DEFAULT_EMAIL_DOMAIN}"

                # Clean candidate email as well
                candidate_email = (
                    candidate_email.replace("\n", "").replace("\r", "").strip()
                )

                # Only pass organization_id if it's a valid UUID (not integer)
                org_id_to_pass = (
                    self.current_org_id if self.current_org_id is not None else None
                )

                candidate = create_candidate(
                    session,
                    email=candidate_email,
                    name=candidate_name,
                    resume_text=resume_text,
                    resume_file_path=resume_path,
                    organization_id=org_id_to_pass,
                    unique_id=candidate_unique_id,
                )
                self.current_candidate_id = candidate.id

                # Create job description
                jd = create_job_description(
                    session,
                    organization_id=self.current_org_id,
                    title=job_title,
                    content=jd_content,
                )
                self.current_jd_id = jd.id

                # Create interview session
                mode_map = {
                    "standard": SessionMode.STANDARD,
                    "technical": SessionMode.TECHNICAL,
                    "behavioral": SessionMode.BEHAVIORAL,
                    "case_study": SessionMode.CASE_STUDY,
                    "culture_fit": SessionMode.CULTURE_FIT,
                    "stress_test": SessionMode.STRESS_TEST,
                }

                interview = create_interview_session(
                    session,
                    candidate_id=candidate.id,
                    job_description_id=jd.id,
                    session_mode=mode_map.get(session_mode, SessionMode.STANDARD),
                    client_type=self.client_type,
                    config=config or {},
                )
                self.current_session_id = interview.id

                # Update status to in_progress
                update_session_status(session, interview.id, SessionStatus.IN_PROGRESS)

                logger.info(f"Started interview session: {interview.id}")
                return str(interview.id)

        except Exception as e:
            logger.error(f"Failed to start interview session: {e}")
            return None

    def save_question(
        self, question_number: int, question_text: str, question_type: str = "standard"
    ) -> Optional[str]:
        """Save a question to the database

        Returns:
            Question ID if successful, None otherwise
        """
        if not self.current_session_id:
            logger.warning("No active session to save question")
            return None

        try:
            with get_session() as session:
                type_map = {
                    "standard": QuestionType.STANDARD,
                    "follow_up": QuestionType.FOLLOW_UP,
                    "technical": QuestionType.TECHNICAL,
                    "behavioral": QuestionType.BEHAVIORAL,
                    "scenario": QuestionType.SCENARIO,
                }

                question = create_question(
                    session,
                    session_id=self.current_session_id,
                    question_number=question_number,
                    question_text=question_text,
                    question_type=type_map.get(question_type, QuestionType.STANDARD),
                )

                self.question_map[question_number] = question.id
                logger.debug(f"Saved question {question_number}: {question.id}")
                return str(question.id)

        except Exception as e:
            logger.error(f"Failed to save question: {e}")
            return None

    def save_response(
        self,
        question_number: int,
        response_text: str,
        audio_path: Optional[str] = None,
        response_time: Optional[float] = None,
        is_follow_up: bool = False,
    ) -> Optional[str]:
        """Save a candidate response to the database

        Returns:
            Response ID if successful, None otherwise
        """
        question_id = self.question_map.get(question_number)
        if not question_id:
            logger.warning(f"No question found for number {question_number}")
            return None

        try:
            with get_session() as session:
                response = create_response(
                    session,
                    question_id=question_id,
                    response_text=response_text,
                    response_audio_path=audio_path,
                    response_time_seconds=response_time,
                    is_follow_up=is_follow_up,
                )

                logger.debug(f"Saved response for question {question_number}")
                return str(response.id)

        except Exception as e:
            logger.error(f"Failed to save response: {e}")
            return None

    def save_grade(
        self, response_id: str, grade: int, feedback: Optional[str] = None
    ) -> bool:
        """Save a grade for a response

        Returns:
            True if successful, False otherwise
        """
        try:
            with get_session() as session:
                create_grade(
                    session,
                    response_id=uuid.UUID(response_id),
                    grade=grade,
                    feedback_text=feedback,
                )
                logger.debug(f"Saved grade {grade} for response {response_id}")
                return True

        except Exception as e:
            logger.error(f"Failed to save grade: {e}")
            return False

    def save_session_result(
        self,
        average_grade: float,
        ai_feedback: str,
        strengths: Optional[list[str]] = None,
        improvements: Optional[list[str]] = None,
    ) -> bool:
        """Save the final session result

        Returns:
            True if successful, False otherwise
        """
        if not self.current_session_id:
            logger.warning("No active session to save result")
            return False

        try:
            with get_session() as session:
                # Determine recommendation based on grade
                if average_grade >= 8:
                    recommendation = RecommendationType.STRONGLY_RECOMMEND
                elif average_grade >= 7:
                    recommendation = RecommendationType.RECOMMEND
                elif average_grade >= 5:
                    recommendation = RecommendationType.NEUTRAL
                elif average_grade >= 3:
                    recommendation = RecommendationType.NOT_RECOMMEND
                else:
                    recommendation = RecommendationType.STRONGLY_NOT_RECOMMEND

                create_session_result(
                    session,
                    session_id=self.current_session_id,
                    average_grade=average_grade,
                    ai_feedback=ai_feedback,
                    strengths=strengths or [],
                    improvements=improvements or [],
                    recommendation=recommendation,
                )

                # Update session status to completed
                update_session_status(
                    session, self.current_session_id, SessionStatus.COMPLETED
                )

                logger.info(f"Saved session result with average grade: {average_grade}")
                return True

        except Exception as e:
            logger.error(f"Failed to save session result: {e}")
            return False

    def add_questions_to_bank(
        self, job_title: str, questions: list[str], category: str = "general"
    ) -> int:
        """Add questions to the question bank

        Returns:
            Number of questions added
        """
        count = 0

        # Skip if organization ID is not valid (e.g., legacy integer ID)
        if self.current_org_id is None:
            logger.warning(
                "Skipping question bank operations due to invalid organization ID"
            )
            return count

        try:
            with get_session() as session:
                for question in questions:
                    add_to_question_bank(
                        session,
                        job_role=job_title,
                        question_text=question,
                        organization_id=self.current_org_id,
                        question_category=category,
                    )
                    count += 1

                logger.info(f"Added {count} questions to bank")

        except Exception as e:
            logger.error(f"Failed to add questions to bank: {e}")

        return count

    def get_questions_from_bank(self, job_title: str, limit: int = 10) -> list[str]:
        """Get questions from the question bank

        Returns:
            List of question texts
        """
        questions = []

        # Skip if organization ID is not valid (e.g., legacy integer ID)
        if self.current_org_id is None:
            logger.warning(
                "Skipping question bank retrieval due to invalid organization ID"
            )
            return questions

        try:
            with get_session() as session:
                db_questions = get_questions_from_bank(
                    session,
                    job_role=job_title,
                    limit=limit,
                    organization_id=self.current_org_id,
                )
                questions = [q.question_text for q in db_questions]
                logger.debug(f"Retrieved {len(questions)} questions from bank")

        except Exception as e:
            logger.error(f"Failed to get questions from bank: {e}")

        return questions

    def save_candidate_similarity(
        self, other_candidate_id: str, similarity_score: float
    ) -> bool:
        """Save similarity score between current candidate and another

        Returns:
            True if successful, False otherwise
        """
        if not self.current_candidate_id:
            logger.warning("No current candidate to save similarity")
            return False

        try:
            with get_session() as session:
                create_candidate_similarity(
                    session,
                    candidate_id_1=self.current_candidate_id,
                    candidate_id_2=int(other_candidate_id),
                    similarity_score=similarity_score,
                )
                logger.debug(f"Saved similarity score: {similarity_score}")
                return True

        except Exception as e:
            logger.error(f"Failed to save similarity: {e}")
            return False

    def get_similar_candidates(
        self, min_score: float = 0.7, limit: int = 5
    ) -> list[dict[str, Any]]:
        """Get candidates similar to the current candidate

        Returns:
            List of similar candidates with scores
        """
        if not self.current_candidate_id:
            logger.warning("No current candidate to find similarities")
            return []

        try:
            with get_session() as session:
                similar = db_get_similar_candidates(
                    session,
                    candidate_id=self.current_candidate_id,
                    min_score=min_score,
                    limit=limit,
                )

                result = []
                for item in similar:
                    result.append(
                        {
                            "id": str(item["candidate"].id),
                            "name": item["candidate"].name,
                            "email": item["candidate"].email,
                            "similarity_score": item["similarity_score"],
                        }
                    )

                logger.debug(f"Found {len(result)} similar candidates")
                return result

        except Exception as e:
            logger.error(f"Failed to get similar candidates: {e}")
            return []

    def end_session(self, status: str = "completed") -> bool:
        """End the current interview session

        Returns:
            True if successful, False otherwise
        """
        if not self.current_session_id:
            logger.warning("No active session to end")
            return False

        try:
            with get_session() as session:
                status_map = {
                    "completed": SessionStatus.COMPLETED,
                    "cancelled": SessionStatus.CANCELLED,
                    "failed": SessionStatus.FAILED,
                }

                update_session_status(
                    session,
                    self.current_session_id,
                    status_map.get(status, SessionStatus.COMPLETED),
                )

                logger.info(f"Ended session with status: {status}")

                # Clear current session data
                self.current_session_id = None
                self.question_map = {}

                return True

        except Exception as e:
            logger.error(f"Failed to end session: {e}")
            return False

    def update_liveness_check_status(self, passed: bool) -> bool:
        """Update the liveness check status for the current session."""
        if not self.current_session_id:
            logger.warning("No active session to update liveness status.")
            return False

        try:
            with get_session() as session:
                update_liveness_check_status(session, self.current_session_id, passed)
                logger.info(
                    f"Updated liveness check status to {passed} for session {self.current_session_id}"
                )
                return True
        except Exception as e:
            logger.error(f"Failed to update liveness check status: {e}")
            return False
