# app/api/v1/endpoints/questions.py

import logging

from fastapi import APIRouter, Depends, HTTPException

# Import dependencies
from app.core.dependencies import (
    create_interview_session,
    get_llm_client,
    get_logger,
    get_system_config,
)

# Import exceptions
from app.core.exceptions import DatabaseException, LLMException

# Import schemas
from app.schemas.questions import (
    FollowUpQuestionRequest,
    FollowUpQuestionResponse,
    QuestionBankRequest,
    QuestionBankResponse,
    QuestionGenerationRequest,
    QuestionGenerationResponse,
    QuestionSearchRequest,
    QuestionSearchResponse,
    QuestionValidationRequest,
    QuestionValidationResponse,
)

# Import interview engine
from system.interview.interview_engine import InterviewEngine

# Create router
router = APIRouter(prefix="/questions", tags=["Questions"])


@router.post("/generate", response_model=QuestionGenerationResponse)
async def generate_questions(
    request: QuestionGenerationRequest,
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_system_config),
):
    """
    Generate interview questions based on job description and resume.

    This endpoint allows generating questions without creating a full interview session.
    Useful for previewing questions or building question banks.
    """
    try:
        # Create a temporary interview engine
        llm_client = get_llm_client()
        engine = InterviewEngine(llm_client, config, logger)

        # Generate questions
        questions = engine.generate_interview_questions(
            request.job_description, request.resume
        )

        # Limit to requested number
        if len(questions) > request.num_questions:
            questions = questions[: request.num_questions]

        # Try to extract job title
        import re

        job_title_match = re.search(
            r"Job Title:\s*(.+)", request.job_description, re.IGNORECASE
        )
        job_title = job_title_match.group(1).strip() if job_title_match else None

        return QuestionGenerationResponse(
            questions=questions,
            num_questions=len(questions),
            job_title=job_title,
            source="generated",
        )

    except Exception as e:
        logger.error(f"Error generating questions: {e}")
        raise LLMException(str(e)) from e


@router.post("/follow-up", response_model=FollowUpQuestionResponse)
async def generate_follow_up(
    request: FollowUpQuestionRequest,
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_system_config),
):
    """
    Generate a follow-up question based on candidate's response.

    This helps create dynamic interview flows based on candidate answers.
    """
    try:
        # Create temporary engine
        llm_client = get_llm_client()
        engine = InterviewEngine(llm_client, config, logger)

        # Generate follow-up
        follow_up = engine.generate_follow_up(
            request.original_question,
            request.candidate_response,
            request.job_description,
            request.resume,
        )

        return FollowUpQuestionResponse(follow_up_question=follow_up, context_used=True)

    except Exception as e:
        logger.error(f"Error generating follow-up: {e}")
        raise LLMException(str(e)) from e


@router.post("/bank/add", response_model=QuestionBankResponse)
async def add_to_question_bank(
    request: QuestionBankRequest,
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_system_config),
):
    """
    Add questions to the question bank for future use.

    This helps build a repository of good questions for specific job roles.
    """
    try:
        # Create temporary engine
        llm_client = get_llm_client()
        engine = InterviewEngine(llm_client, config, logger)

        # Store questions
        success = engine.store_questions_in_db(request.job_title, request.questions)

        if not success:
            raise DatabaseException("Failed to store questions in database")

        return QuestionBankResponse(
            questions_added=len(request.questions),
            job_title=request.job_title,
            category=request.category,
            status="success",
        )

    except Exception as e:
        logger.error(f"Error adding to question bank: {e}")
        raise


@router.post("/bank/search", response_model=QuestionSearchResponse)
async def search_question_bank(
    request: QuestionSearchRequest,
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_system_config),
):
    """
    Search for existing questions in the question bank by job title.

    Returns relevant questions that have been previously stored.
    """
    try:
        # Use ChromaDB to search
        from system.database.chromaDB import find_relevant_questions, setup_chromadb

        # Initialize ChromaDB
        client, questions_collection, _ = setup_chromadb()

        # Search for questions
        questions = find_relevant_questions(
            questions_collection,
            f"Job Title: {request.job_title}",
            "",  # Empty resume for job-title-only search
            n=request.limit,
        )

        # Validate that results are actual questions
        valid_questions = []
        for q in questions:
            if (
                q
                and len(q) > 10
                and (
                    "?" in q
                    or any(
                        q.lower().startswith(word)
                        for word in [
                            "what",
                            "how",
                            "why",
                            "when",
                            "where",
                            "tell",
                            "explain",
                            "describe",
                        ]
                    )
                )
            ):
                valid_questions.append(q)

        return QuestionSearchResponse(
            questions=valid_questions,
            job_title=request.job_title,
            total_found=len(valid_questions),
            source="question_bank",
        )

    except Exception as e:
        logger.error(f"Error searching question bank: {e}")
        return QuestionSearchResponse(
            questions=[],
            job_title=request.job_title,
            total_found=0,
            source="question_bank",
        )


@router.post("/validate", response_model=QuestionValidationResponse)
async def validate_question(
    request: QuestionValidationRequest, logger: logging.Logger = Depends(get_logger)
):
    """
    Validate if a given text is a proper interview question.

    Useful for filtering and quality control of questions.
    """
    try:
        text = request.text.strip()

        # Length validation
        if len(text) < 10:
            return QuestionValidationResponse(
                is_valid=False, reason="Text too short to be a meaningful question"
            )

        if len(text) > 1000:
            return QuestionValidationResponse(
                is_valid=False, reason="Text too long for a single question"
            )

        # Check for question indicators
        text_lower = text.lower()

        # Direct question mark
        has_question_mark = "?" in text

        # Question starters
        question_starters = [
            "what",
            "how",
            "why",
            "when",
            "where",
            "who",
            "which",
            "tell",
            "explain",
            "describe",
            "discuss",
            "elaborate",
            "can you",
            "could you",
            "would you",
            "will you",
            "do you",
            "have you",
            "are you",
            "is there",
            "what is",
            "what are",
        ]

        starts_with_question = any(
            text_lower.startswith(starter) for starter in question_starters
        )

        # Determine question type
        question_type = None
        if any(
            word in text_lower
            for word in ["experience", "background", "worked", "project"]
        ):
            question_type = "behavioral"
        elif any(
            word in text_lower
            for word in ["code", "algorithm", "implement", "design", "architecture"]
        ):
            question_type = "technical"
        else:
            question_type = "open-ended"

        # Valid if has question mark or starts with question word
        is_valid = has_question_mark or starts_with_question

        return QuestionValidationResponse(
            is_valid=is_valid,
            reason=None if is_valid else "Text doesn't appear to be a question",
            question_type=question_type if is_valid else None,
        )

    except Exception as e:
        logger.error(f"Error validating question: {e}")
        return QuestionValidationResponse(
            is_valid=False, reason=f"Validation error: {e!s}"
        )


@router.get("/bank/stats")
async def get_question_bank_stats(logger: logging.Logger = Depends(get_logger)):
    """
    Get statistics about the question bank.

    Returns count of questions by job role and other metrics.
    """
    try:
        from system.database.chromaDB import setup_chromadb

        # Initialize ChromaDB
        client, questions_collection, _ = setup_chromadb()

        # Get total count
        total_questions = questions_collection.count()

        # Get sample to analyze job roles (ChromaDB doesn't have aggregation)
        sample_size = min(1000, total_questions)
        if sample_size > 0:
            results = questions_collection.get(limit=sample_size)

            # Count by job title
            job_title_counts = {}
            if results and "metadatas" in results:
                for metadata in results["metadatas"]:
                    if metadata and "job_title" in metadata:
                        title = metadata["job_title"]
                        job_title_counts[title] = job_title_counts.get(title, 0) + 1
        else:
            job_title_counts = {}

        return {
            "total_questions": total_questions,
            "job_roles": len(job_title_counts),
            "questions_by_role": job_title_counts,
            "database_type": "ChromaDB",
        }

    except Exception as e:
        logger.error(f"Error getting question bank stats: {e}")
        raise DatabaseException(str(e)) from e
