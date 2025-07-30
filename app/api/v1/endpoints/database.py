# app/api/v1/endpoints/database.py

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

# Import dependencies
from app.core.dependencies import get_logger

# Import exceptions
from app.core.exceptions import DatabaseException

# Import schemas
from app.schemas.database import (
    DatabaseHealthResponse,
    DatabaseStatsResponse,
    SessionListItem,
    SessionListRequest,
    SessionListResponse,
    SimilarCandidateItem,
    SimilarCandidatesRequest,
    SimilarCandidatesResponse,
    SimilarResponseItem,
    SimilarResponseRequest,
    SimilarResponsesResponse,
    StoreQuestionsRequest,
    StoreQuestionsResponse,
    StoreResponseRequest,
    StoreResponseResponse,
)

# Import database functions
from db import SessionStatus, get_all_sessions, get_session
from system.database.chromaDB import (
    add_standard_questions,
    find_similar_candidates,
    find_similar_responses,
    get_chromadb_stats,
    setup_chromadb,
    store_candidate_response,
)

# Create router
router = APIRouter(tags=["Database"])


@router.get("/stats", response_model=DatabaseStatsResponse)
async def get_database_statistics(logger: logging.Logger = Depends(get_logger)):
    """
    Get database statistics including counts and storage size.

    Returns information about stored questions and responses.
    """
    try:
        stats = get_chromadb_stats()

        # Get collection names
        client, questions_collection, responses_collection = setup_chromadb()
        collections = ["standard_questions", "candidate_responses"]

        # Estimate storage size (rough calculation)
        total_items = (
            stats["standard_questions_count"] + stats["candidate_responses_count"]
        )
        # Assume average item size of 1KB
        storage_size_mb = (total_items * 1024) / (1024 * 1024)

        return DatabaseStatsResponse(
            standard_questions_count=stats["standard_questions_count"],
            candidate_responses_count=stats["candidate_responses_count"],
            storage_size_mb=round(storage_size_mb, 2),
            collections=collections,
        )

    except Exception as e:
        logger.error(f"Error getting database stats: {e}")
        raise DatabaseException(str(e)) from e


@router.post("/similar-responses", response_model=SimilarResponsesResponse)
async def find_similar_candidate_responses(
    request: SimilarResponseRequest, logger: logging.Logger = Depends(get_logger)
):
    """
    Find similar high-quality responses from other candidates.

    Useful for comparing candidate responses and finding exemplary answers.
    """
    try:
        # Setup ChromaDB
        client, _, responses_collection = setup_chromadb()

        # Find similar responses
        responses, metadatas = find_similar_responses(
            responses_collection,
            request.response,
            min_grade=request.min_grade,
            n=request.limit,
        )

        # Format results
        similar_items = []
        for resp, meta in zip(responses, metadatas):
            if meta:  # Ensure metadata exists
                similar_items.append(
                    SimilarResponseItem(
                        response=resp,
                        grade=meta.get("grade", 0),
                        candidate_id=meta.get("candidate_id", "Unknown"),
                        similarity_score=0.0,  # ChromaDB doesn't return similarity scores directly
                        question=meta.get("question", None),
                    )
                )

        return SimilarResponsesResponse(
            similar_responses=similar_items,
            total_found=len(similar_items),
            min_grade_used=request.min_grade,
        )

    except Exception as e:
        logger.error(f"Error finding similar responses: {e}")
        return SimilarResponsesResponse(
            similar_responses=[], total_found=0, min_grade_used=request.min_grade
        )


@router.post("/similar-candidates", response_model=SimilarCandidatesResponse)
async def find_similar_candidate_profiles(
    request: SimilarCandidatesRequest, logger: logging.Logger = Depends(get_logger)
):
    """
    Find candidates with similar response patterns.

    Analyzes overall response patterns to find candidates with similar profiles.
    """
    try:
        # Setup ChromaDB
        client, _, responses_collection = setup_chromadb()

        # Find similar candidates
        candidate_ids = find_similar_candidates(
            responses_collection,
            request.combined_responses,
            n=request.limit * 3,  # Get more to filter unique candidates
        )

        # Remove duplicates and create response
        seen_candidates = set()
        similar_candidates = []

        for candidate_id in candidate_ids:
            if (
                candidate_id not in seen_candidates
                and len(similar_candidates) < request.limit
            ):
                seen_candidates.add(candidate_id)
                similar_candidates.append(
                    SimilarCandidateItem(
                        candidate_id=candidate_id,
                        candidate_name=None,  # Would need to query from main DB
                        similarity_score=0.0,  # ChromaDB doesn't provide this directly
                        average_grade=None,  # Would need to calculate from responses
                    )
                )

        return SimilarCandidatesResponse(
            similar_candidates=similar_candidates, total_found=len(similar_candidates)
        )

    except Exception as e:
        logger.error(f"Error finding similar candidates: {e}")
        return SimilarCandidatesResponse(similar_candidates=[], total_found=0)


@router.post("/store-response", response_model=StoreResponseResponse)
async def store_response_endpoint(
    request: StoreResponseRequest, logger: logging.Logger = Depends(get_logger)
):
    """
    Store a candidate response in the database.

    Saves responses for future analysis and comparison.
    """
    try:
        # Setup ChromaDB
        client, _, responses_collection = setup_chromadb()

        # Store response
        success = store_candidate_response(
            responses_collection,
            request.question,
            request.response,
            request.grade,
            request.candidate_id,
        )

        if not success:
            raise DatabaseException("Failed to store response")

        return StoreResponseResponse(
            stored=True,
            candidate_id=request.candidate_id,
            response_id=f"resp_{request.candidate_id}_{responses_collection.count()}",
        )

    except Exception as e:
        logger.error(f"Error storing response: {e}")
        raise


@router.post("/store-questions", response_model=StoreQuestionsResponse)
async def store_interview_questions(
    request: StoreQuestionsRequest, logger: logging.Logger = Depends(get_logger)
):
    """
    Store interview questions in the question bank.

    Builds a repository of questions for specific job roles.
    """
    try:
        # Setup ChromaDB
        client, questions_collection, _ = setup_chromadb()

        # Store questions
        success = add_standard_questions(
            questions_collection, request.job_title, request.questions
        )

        if not success:
            raise DatabaseException("Failed to store questions")

        return StoreQuestionsResponse(
            stored_count=len(request.questions), job_title=request.job_title
        )

    except Exception as e:
        logger.error(f"Error storing questions: {e}")
        raise


@router.get("/health", response_model=DatabaseHealthResponse)
async def check_database_health(logger: logging.Logger = Depends(get_logger)):
    """
    Check database connection health and capabilities.

    Verifies ChromaDB and optional PostgreSQL connections.
    """
    try:
        # Check ChromaDB
        chromadb_status = "healthy"
        collections_accessible = True
        can_read = True
        can_write = True
        error_message = None

        try:
            client, questions_collection, responses_collection = setup_chromadb()

            # Test read
            _ = questions_collection.count()
            _ = responses_collection.count()

            # Test write (and immediate delete)
            test_id = "health_check_test"
            questions_collection.add(documents=["Health check test"], ids=[test_id])
            questions_collection.delete(ids=[test_id])

        except Exception as e:
            chromadb_status = "unhealthy"
            collections_accessible = False
            can_read = False
            can_write = False
            error_message = str(e)

        # Check PostgreSQL if available
        postgresql_status = None
        try:
            from db import get_db

            db = get_db()
            postgresql_status = "healthy" if db.test_connection() else "unhealthy"
        except Exception:
            postgresql_status = "not_configured"

        return DatabaseHealthResponse(
            chromadb_status=chromadb_status,
            postgresql_status=postgresql_status,
            collections_accessible=collections_accessible,
            can_write=can_write,
            can_read=can_read,
            error_message=error_message,
        )

    except Exception as e:
        logger.error(f"Error checking database health: {e}")
        return DatabaseHealthResponse(
            chromadb_status="error",
            postgresql_status="error",
            collections_accessible=False,
            can_write=False,
            can_read=False,
            error_message=str(e),
        )


@router.delete("/cleanup-old-data")
async def cleanup_old_data(
    days_old: int = 30, logger: logging.Logger = Depends(get_logger)
):
    """
    Clean up old data from the database.

    Removes data older than specified days (admin function).
    """
    # This would need to be implemented based on your retention policy
    # For now, return a placeholder response
    return {
        "message": f"Cleanup for data older than {days_old} days not implemented yet",
        "reason": "ChromaDB doesn't support date-based queries natively",
    }


@router.get("/export")
async def export_database_data(
    collection: str = "all",
    format: str = "json",
    logger: logging.Logger = Depends(get_logger),
):
    """
    Export database data for backup or analysis.

    Exports questions and/or responses in specified format.
    """
    try:
        client, questions_collection, responses_collection = setup_chromadb()

        export_data = {}

        if collection in ["all", "questions"]:
            # Export questions
            questions_data = questions_collection.get()
            export_data["questions"] = {
                "documents": questions_data.get("documents", []),
                "metadatas": questions_data.get("metadatas", []),
                "count": questions_collection.count(),
            }

        if collection in ["all", "responses"]:
            # Export responses (limited to prevent large exports)
            responses_data = responses_collection.get(limit=1000)
            export_data["responses"] = {
                "documents": responses_data.get("documents", []),
                "metadatas": responses_data.get("metadatas", []),
                "count": responses_collection.count(),
                "note": "Limited to 1000 responses",
            }

        return export_data

    except Exception as e:
        logger.error(f"Error exporting data: {e}")
        raise DatabaseException(str(e)) from e


@router.get("/sessions", response_model=SessionListResponse)
async def list_all_sessions(
    limit: Optional[int] = 50,
    offset: int = 0,
    status: Optional[str] = None,
    logger: logging.Logger = Depends(get_logger),
):
    """
    Get a list of all interview sessions with pagination.

    Supports filtering by status and pagination for large datasets.
    Useful for finding historical session IDs to view results.
    """
    try:
        # Validate status if provided
        status_filter = None
        if status:
            try:
                status_filter = SessionStatus(status.lower())
            except ValueError as e:
                valid_statuses = [s.value for s in SessionStatus]
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid status. Valid options: {valid_statuses}",
                ) from e

        # Get sessions from database
        with get_session() as db_session:
            sessions = get_all_sessions(
                db_session, limit=limit, offset=offset, status=status_filter
            )

            # Get total count for pagination info
            # For simplicity, we'll use the current batch size as total
            # In production, you might want a separate count query
            total_count = len(sessions) + offset

            # Convert to response format
            session_items = []
            for session in sessions:
                session_items.append(
                    SessionListItem(
                        session_id=str(session.id),
                        candidate_id=str(session.candidate_id),
                        candidate_unique_id=session.candidate.unique_id
                        if session.candidate
                        else None,
                        candidate_name=session.candidate.name,
                        candidate_email=session.candidate.email,
                        job_title=session.job_description.title,
                        status=session.status.value,
                        session_mode=session.session_mode.value,
                        started_at=session.started_at,
                        completed_at=session.completed_at,
                        duration_seconds=session.duration_seconds,
                        client_type=session.client_type.value,
                    )
                )

            return SessionListResponse(
                sessions=session_items,
                total_count=total_count,
                limit=limit or 50,
                offset=offset,
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        raise HTTPException(
            status_code=500, detail="Internal server error while listing sessions"
        ) from e
