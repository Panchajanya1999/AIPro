# app/api/v1/endpoints/interview.py

import logging
import os
import random
import time
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

# Import dependencies
from app.core.dependencies import (
    cleanup_session,
    cleanup_temp_file,
    create_interview_session,
    get_active_sessions,
    get_api_config,
    get_interview_session,
    get_logger,
    save_uploaded_file,
    store_session,
)

# Import exceptions
from app.core.exceptions import (
    AudioProcessingException,
    FileSizeLimitException,
    InvalidFileTypeException,
    SessionLimitExceededException,
    SessionNotFoundException,
)

# Import schemas
from app.schemas.interview import (
    ActiveSessionsResponse,
    AudioSubmissionResponse,
    FileUploadResponse,
    InterviewPrepareRequest,
    InterviewPrepareResponse,
    InterviewResultsResponse,
    InterviewStartRequest,
    InterviewStartResponse,
    JobDescriptionUploadResponse,
    ResumeUploadResponse,
    SessionSummaryResponse,
)

# Import database functions
from db import get_session as get_db_session
from db.crud import get_candidate_by_unique_id, get_session_by_id, get_session_result
from db.models import InterviewSession

# Import resource manager
from utils.resources.resource_manager import ResourceManager

# Create router
router = APIRouter(tags=["Interview"])


# Helper function to determine if follow-up should be generated
def should_generate_follow_up(session, question_number: int, grade: int) -> bool:
    """
    Determine if a follow-up question should be generated based on configuration and limits.

    Args:
        session: Current interview session
        question_number: Current question number
        grade: Grade of the current response

    Returns:
        True if follow-up should be generated, False otherwise
    """
    config = session.config

    # Initialize follow-up count tracking if not exists
    if not hasattr(session, "follow_up_counts"):
        session.follow_up_counts = {}

    # Get current follow-up count for this question
    current_count = session.follow_up_counts.get(question_number, 0)

    # Determine how many follow-ups to generate based on adaptive logic
    if config.adaptive_follow_ups:
        if grade >= config.grade_threshold_reduce_followups:
            # High-quality response - use minimum follow-ups
            max_allowed = config.min_follow_ups
        elif grade <= config.grade_threshold_increase_followups:
            # Low-quality response - use maximum follow-ups
            max_allowed = config.max_follow_ups
        else:
            # Average response - random between min and max
            max_allowed = random.randint(config.min_follow_ups, config.max_follow_ups)
    else:
        # Non-adaptive mode - random between min and max
        max_allowed = random.randint(config.min_follow_ups, config.max_follow_ups)

    # Check if we should generate a follow-up
    if current_count < max_allowed:
        # Increment the count
        session.follow_up_counts[question_number] = current_count + 1
        return True

    return False


@router.post("/prepare", response_model=InterviewPrepareResponse)
async def prepare_interview(
    request: InterviewPrepareRequest,
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_api_config),
):
    """
    Prepare an interview session by processing job description and resume.

    This endpoint:
    1. Creates a new interview session
    2. Loads and validates the job description and resume
    3. Generates interview questions
    4. Returns session ID and questions
    """
    try:
        # Create new interview session
        session = create_interview_session()

        # Save JD and resume to temp files
        jd_path = save_uploaded_file(
            request.job_description.encode("utf-8"), "temp_jd.txt", "session_temp"
        )
        resume_path = save_uploaded_file(
            request.resume.encode("utf-8"), "temp_resume.txt", "session_temp"
        )

        # Load documents
        if not session.load_documents(jd_path, resume_path):
            raise HTTPException(status_code=400, detail="Failed to load documents")

        # Prepare interview
        if not session.prepare_interview():
            raise HTTPException(status_code=500, detail="Failed to prepare interview")

        # Store session with candidate ID
        store_session(session.candidate_id, session)

        # Cleanup temp files
        cleanup_temp_file(jd_path)
        cleanup_temp_file(resume_path)

        return InterviewPrepareResponse(
            session_id=session.candidate_id,
            candidate_name=session.candidate_name,
            candidate_email=getattr(session, "candidate_email", ""),
            job_title=session.job_title,
            questions=session.questions,
            num_questions=len(session.questions),
            interview_mode=session.config.interview_mode,
        )

    except Exception as e:
        logger.error(f"Error preparing interview: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/prepare-files", response_model=InterviewPrepareResponse)
async def prepare_interview_with_files(
    jd_file: UploadFile = File(..., description="Job description file"),
    resume_file: UploadFile = File(..., description="Resume PDF file"),
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_api_config),
):
    """
    Prepare interview with file uploads instead of text.
    Accepts PDF/DOC/TXT for job description and PDF for resume.
    """
    try:
        # Validate file types
        jd_ext = os.path.splitext(jd_file.filename)[1].lower()
        if jd_ext not in [".txt", ".pdf", ".doc", ".docx"]:
            raise InvalidFileTypeException(jd_ext, [".txt", ".pdf", ".doc", ".docx"])

        resume_ext = os.path.splitext(resume_file.filename)[1].lower()
        if resume_ext not in config.allowed_resume_extensions:
            raise InvalidFileTypeException(resume_ext, config.allowed_resume_extensions)

        # Check file sizes
        jd_content = await jd_file.read()
        if len(jd_content) > config.max_upload_size:
            raise FileSizeLimitException(len(jd_content), config.max_upload_size)

        resume_content = await resume_file.read()
        if len(resume_content) > config.max_upload_size:
            raise FileSizeLimitException(len(resume_content), config.max_upload_size)

        # Create session
        session = create_interview_session()

        # Save files
        jd_path = save_uploaded_file(jd_content, jd_file.filename, "session_temp")
        resume_path = save_uploaded_file(
            resume_content, resume_file.filename, "session_temp"
        )

        # Process
        if not session.load_documents(jd_path, resume_path):
            raise HTTPException(status_code=400, detail="Failed to process documents")

        if not session.prepare_interview():
            raise HTTPException(status_code=500, detail="Failed to prepare interview")

        # Store session
        store_session(session.candidate_id, session)

        # Cleanup
        cleanup_temp_file(jd_path)
        cleanup_temp_file(resume_path)

        return InterviewPrepareResponse(
            session_id=session.candidate_id,
            candidate_name=session.candidate_name,
            candidate_email=getattr(session, "candidate_email", ""),
            job_title=session.job_title,
            questions=session.questions,
            num_questions=len(session.questions),
            interview_mode=session.config.interview_mode,
        )

    except Exception as e:
        logger.error(f"Error preparing interview with files: {e}")
        # Add more detailed error information
        import traceback

        logger.error(f"Full traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=500, detail=f"Failed to prepare interview: {e}"
        ) from e


@router.post("/{session_id}/start", response_model=InterviewStartResponse)
async def start_interview(
    session_id: str,
    request: InterviewStartRequest,
    logger: logging.Logger = Depends(get_logger),
):
    """
    Start the interview session with optional panel introduction.
    """
    session = get_interview_session(session_id)
    if not session:
        raise SessionNotFoundException(session_id)

    try:
        # Update interview mode if different
        if request.interview_mode != session.config.interview_mode:
            session.tts_handler.set_interview_mode(request.interview_mode.value)

        # Start session timing
        session.session_start_time = time.time()

        # Panel introduction if multi-voice
        panel_introduced = False
        if request.multi_voice and session.config.multi_voice_enabled:
            session.tts_handler.panel_introduction()
            panel_introduced = True

        return InterviewStartResponse(
            status="started",
            message=f"Interview session started for {session.candidate_name}",
            panel_introduced=panel_introduced,
        )

    except Exception as e:
        logger.error(f"Error starting interview: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/{session_id}/record-answer", response_model=AudioSubmissionResponse)
async def submit_answer(
    session_id: str,
    question_number: int = Form(..., ge=1),
    audio_file: UploadFile = File(..., description="Audio recording"),
    logger: logging.Logger = Depends(get_logger),
    config=Depends(get_api_config),
):
    """
    Submit audio answer for a question and get transcription, grade, and follow-up.
    """
    session = get_interview_session(session_id)
    if not session:
        raise SessionNotFoundException(session_id)

    try:
        # Validate audio file
        audio_ext = os.path.splitext(audio_file.filename)[1].lower()
        if audio_ext not in config.allowed_audio_extensions:
            raise InvalidFileTypeException(audio_ext, config.allowed_audio_extensions)

        # Save audio file
        audio_content = await audio_file.read()
        audio_path = save_uploaded_file(
            audio_content,
            f"answer_{question_number}{audio_ext}",
            f"session_{session_id}",
        )

        # Create resource manager for this request
        resource_manager = ResourceManager()
        resource_manager.add_temp_file(audio_path)

        start_time = time.time()

        # Transcribe audio
        transcription = session.audio_handler.transcribe_audio(audio_path)
        if not transcription or transcription == "[No audible response detected]":
            raise AudioProcessingException("No audible response detected in audio")

        response_time = time.time() - start_time

        # Get the question
        if question_number > len(session.questions):
            raise HTTPException(status_code=400, detail="Invalid question number")

        question = session.questions[question_number - 1]

        # Grade the response first
        grade = session.interview_engine.grade_response(
            question, transcription, transcription, session.jd, session.resume
        )

        # Generate follow-up based on limits and quality
        follow_up = None

        # Check if we should generate a follow-up
        if should_generate_follow_up(session, question_number, grade):
            follow_up = session.interview_engine.generate_follow_up(
                question, transcription, session.jd, session.resume
            )

        # Store in session (simplified for now)
        session.response_times.append(response_time)
        session.grades.append(grade)

        # Initialize follow-up tracking if not exists
        if not hasattr(session, "last_follow_up_question"):
            session.last_follow_up_question = None
        if not hasattr(session, "current_parent_question"):
            session.current_parent_question = None
        if not hasattr(session, "expected_question_number"):
            session.expected_question_number = 1

        # Determine if this is a follow-up based on multiple criteria
        is_follow_up = False

        # Method 1: Check if the question matches the last generated follow-up
        if (
            (
                session.last_follow_up_question
                and question == session.last_follow_up_question
            )
            or (
                len(session.question_response_pairs) > 0
                and question_number == session.expected_question_number - 1
            )
            or (
                len(session.question_response_pairs) > 0
                and question == session.question_response_pairs[-1]["question"]
            )
        ):
            is_follow_up = True

        if is_follow_up and len(session.question_response_pairs) > 0:
            # This is a follow-up question - add to the most recent parent question
            latest_qr_pair = session.question_response_pairs[-1]
            latest_qr_pair["follow_ups"].append((question, transcription))
            latest_qr_pair["grades"]["follow_ups"].append(
                {"question": question, "response": transcription, "grade": grade}
            )
            # Recalculate final grade
            all_grades = [latest_qr_pair["grades"]["parent"]] + [
                f["grade"] for f in latest_qr_pair["grades"]["follow_ups"]
            ]
            latest_qr_pair["final_grade"] = round(sum(all_grades) / len(all_grades), 2)

            print(
                f"[DEBUG] Added follow-up to parent question. Follow-ups count: {len(latest_qr_pair['follow_ups'])}"
            )
        else:
            # This is a parent question
            session.question_response_pairs.append(
                {
                    "question": question,
                    "response": transcription,
                    "follow_ups": [],
                    "grades": {"parent": grade, "follow_ups": []},
                    "final_grade": grade,
                }
            )
            session.current_parent_question = question
            session.expected_question_number = question_number + 1

            print(
                f"[DEBUG] Added new parent question. Total parent questions: {len(session.question_response_pairs)}"
            )

        # Update the last follow-up question for next iteration
        session.last_follow_up_question = follow_up

        # Store in database
        session.interview_engine.store_candidate_response_in_db(
            question, transcription, grade, session.candidate_id
        )

        # Cleanup
        resource_manager.cleanup_files()

        return AudioSubmissionResponse(
            question_number=question_number,
            transcription=transcription,
            follow_up_question=follow_up,
            grade=grade,
            response_time_seconds=round(response_time, 2),
        )

    except Exception as e:
        logger.error(f"Error processing audio answer: {e}")
        raise


@router.get("/{session_id}/results", response_model=InterviewResultsResponse)
async def get_interview_results(
    session_id: str, logger: logging.Logger = Depends(get_logger)
):
    """
    Get final interview results including transcript, grades, and analysis.
    Supports both active in-memory sessions and completed database sessions.
    """
    # First try to get from active sessions (using candidate_id)
    session = get_interview_session(session_id)

    if session:
        # Handle in-memory session
        try:
            # Check if interview has been conducted
            if not session.question_response_pairs:
                logger.warning(
                    f"Session {session_id} has no Q&A data when getting results"
                )
                raise HTTPException(
                    status_code=400,
                    detail="Interview has not been conducted yet. Please complete the interview questions first.",
                )

            # Finalize interview if not already done
            if not session.session_end_time:
                session.session_end_time = time.time()

            results = session.finalize_interview()

            if not results["success"]:
                raise HTTPException(
                    status_code=500, detail=results.get("error", "Unknown error")
                )

            return InterviewResultsResponse(
                session_id=results["candidate_id"],
                candidate_name=results["candidate_name"],
                job_title=session.job_title,
                average_grade=results["average_grade"],
                total_questions=results["total_questions"],
                questions_asked=len(session.question_response_pairs),
                response_times=session.response_times,
                average_response_time=results["average_response_time"],
                transcript=results["saved_paths"]["transcript_path"],
                overall_comment=results.get("overall_comment", ""),
                similar_candidates=results.get("similar_candidates", []),
                session_duration_seconds=results["session_duration"],
                saved_paths=results["saved_paths"],
                question_response_pairs=results.get("question_response_pairs", []),
            )

        except Exception as e:
            logger.error(f"Error getting interview results from active session: {e}")
            raise

    else:
        # Try to get from database (could be numeric session_id or candidate unique_id)
        try:
            with get_db_session() as db:
                db_session = None

                # Try to parse as integer for database session ID
                try:
                    db_session_id = int(session_id)
                    db_session = get_session_by_id(db, db_session_id)
                except ValueError:
                    # Not a numeric ID, try to find by interview_session_id first
                    if hasattr(InterviewSession, "interview_session_id"):
                        db_session = (
                            db.query(InterviewSession)
                            .filter(InterviewSession.interview_session_id == session_id)
                            .first()
                        )
                    else:
                        db_session = None

                    if not db_session:
                        # Try to find by candidate unique_id
                        candidate = get_candidate_by_unique_id(db, session_id)
                        if candidate and candidate.sessions:
                            # Get the most recent session for this candidate
                            db_session = max(
                                candidate.sessions, key=lambda s: s.started_at
                            )

                if not db_session:
                    raise SessionNotFoundException(session_id)

                # Get session result from database
                session_result = get_session_result(db, db_session.id)

                if not session_result:
                    raise HTTPException(
                        status_code=404,
                        detail="Session results not found in database. This session may not have been completed.",
                    )

                # Reconstruct question_response_pairs from database
                question_response_pairs = []
                response_times = []

                for question in sorted(
                    db_session.questions, key=lambda q: q.question_number
                ):
                    qr_pair = {
                        "question": question.question_text,
                        "response": "",
                        "follow_ups": [],
                        "grades": {"parent": 0, "follow_ups": []},
                        "final_grade": 0.0,
                    }

                    # Get responses for this question
                    for response in question.responses:
                        if response.response_text:
                            if not response.is_follow_up:
                                qr_pair["response"] = response.response_text
                                if response.grade:
                                    qr_pair["grades"]["parent"] = (
                                        response.grade.grade_value
                                    )
                                    qr_pair["final_grade"] = response.grade.grade_value
                            else:
                                # This is a follow-up
                                qr_pair["follow_ups"].append(
                                    [question.question_text, response.response_text]
                                )
                                if response.grade:
                                    qr_pair["grades"]["follow_ups"].append(
                                        {
                                            "question": question.question_text,
                                            "response": response.response_text,
                                            "grade": response.grade.grade_value,
                                        }
                                    )

                            # Add response time if available
                            if response.response_time_seconds:
                                response_times.append(response.response_time_seconds)

                    # Recalculate final grade if there are follow-ups
                    if qr_pair["grades"]["follow_ups"]:
                        all_grades = [qr_pair["grades"]["parent"]] + [
                            f["grade"] for f in qr_pair["grades"]["follow_ups"]
                        ]
                        qr_pair["final_grade"] = round(
                            sum(all_grades) / len(all_grades), 2
                        )

                    question_response_pairs.append(qr_pair)

                # Calculate average response time
                avg_response_time = (
                    round(sum(response_times) / len(response_times), 2)
                    if response_times
                    else 0.0
                )

                # Try to find the actual interview session ID by looking for matching directories
                candidate_unique_id = db_session.candidate.unique_id or str(
                    db_session.candidate_id
                )
                interview_session_id = None

                # Manual mapping for legacy sessions
                legacy_session_mapping = {
                    3: "d617b23a",  # Session #3 corresponds to d617b23a
                    # Add more mappings as needed
                }

                if db_session.id in legacy_session_mapping:
                    interview_session_id = legacy_session_mapping[db_session.id]

                # If we have an interview_session_id, try to load from metadata.json
                if interview_session_id:
                    import glob
                    import json
                    import os

                    candidate_dir = f"out/{interview_session_id}_{db_session.candidate.name.replace(' ', '_')}"
                    if os.path.exists(candidate_dir):
                        # Find the latest metadata file
                        metadata_files = glob.glob(
                            os.path.join(candidate_dir, "*_metadata.json")
                        )
                        if metadata_files:
                            latest_metadata = max(metadata_files, key=os.path.getmtime)
                            try:
                                with open(latest_metadata) as f:
                                    metadata = json.load(f)

                                # Reconstruct question_response_pairs from metadata
                                question_response_pairs = []
                                parent_questions = {}

                                for q in metadata["questions"]:
                                    if q["question_type"] == "parent":
                                        qr_pair = {
                                            "question": q["question"],
                                            "response": q["response"],
                                            "follow_ups": [],
                                            "grades": {
                                                "parent": q["grade"],
                                                "follow_ups": [],
                                            },
                                            "final_grade": q.get(
                                                "final_grade", q["grade"]
                                            ),
                                        }
                                        parent_questions[q["question_id"]] = qr_pair
                                        question_response_pairs.append(qr_pair)

                                # Add follow-ups to their parent questions
                                for q in metadata["questions"]:
                                    if (
                                        q["question_type"] == "follow_up"
                                        and q["parent_question_id"] in parent_questions
                                    ):
                                        parent = parent_questions[
                                            q["parent_question_id"]
                                        ]
                                        parent["follow_ups"].append(
                                            [q["question"], q["response"]]
                                        )
                                        parent["grades"]["follow_ups"].append(
                                            {
                                                "question": q["question"],
                                                "response": q["response"],
                                                "grade": q["grade"],
                                            }
                                        )

                                # Use metadata values
                                return InterviewResultsResponse(
                                    session_id=interview_session_id,  # Return the interview session ID
                                    candidate_name=metadata["candidate_name"],
                                    job_title=metadata["job_title"],
                                    average_grade=metadata["average_grade"],
                                    total_questions=len(
                                        [
                                            q
                                            for q in metadata["questions"]
                                            if q["question_type"] == "parent"
                                        ]
                                    ),
                                    questions_asked=len(question_response_pairs),
                                    response_times=metadata.get("response_times", []),
                                    average_response_time=metadata.get(
                                        "average_response_time", 0.0
                                    ),
                                    transcript=os.path.join(
                                        candidate_dir,
                                        os.path.basename(latest_metadata).replace(
                                            "_metadata.json", "_transcript.txt"
                                        ),
                                    ),
                                    overall_comment=metadata.get("overall_comment", ""),
                                    similar_candidates=[],  # Not in metadata
                                    session_duration_seconds=db_session.duration_seconds
                                    or 0,
                                    saved_paths={
                                        "candidate_dir": candidate_dir,
                                        "metadata_path": latest_metadata,
                                        "transcript_path": os.path.join(
                                            candidate_dir,
                                            os.path.basename(latest_metadata).replace(
                                                "_metadata.json", "_transcript.txt"
                                            ),
                                        ),
                                    },
                                    question_response_pairs=question_response_pairs,
                                )
                            except Exception as e:
                                logger.warning(
                                    f"Failed to load metadata from {latest_metadata}: {e}"
                                )

                # Fallback to building from database
                transcript_path = f"out/{candidate_unique_id}_{db_session.candidate.name.replace(' ', '_')}/{db_session.started_at.strftime('%Y%m%d_%H%M%S')}_transcript.txt"

                # Build response from database data
                return InterviewResultsResponse(
                    session_id=str(db_session.id),  # Return the actual session ID
                    candidate_name=db_session.candidate.name,
                    job_title=db_session.job_description.title,
                    average_grade=float(session_result.average_grade)
                    if session_result.average_grade
                    else 0.0,
                    total_questions=len(db_session.questions),
                    questions_asked=len(question_response_pairs),
                    response_times=response_times,
                    average_response_time=avg_response_time,
                    transcript=transcript_path,
                    overall_comment=session_result.ai_feedback or "",
                    similar_candidates=[],  # Could query similarities table
                    session_duration_seconds=db_session.duration_seconds or 0,
                    saved_paths={
                        "candidate_dir": f"out/{candidate_unique_id}_{db_session.candidate.name.replace(' ', '_')}",
                        "metadata_path": f"out/{candidate_unique_id}_{db_session.candidate.name.replace(' ', '_')}/{db_session.started_at.strftime('%Y%m%d_%H%M%S')}_metadata.json",
                        "transcript_path": transcript_path,
                    },
                    question_response_pairs=question_response_pairs,
                )

        except SessionNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error getting interview results from database: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to retrieve session results: {e!s}",
            ) from e


@router.get("/sessions/active", response_model=ActiveSessionsResponse)
async def get_active_interview_sessions(
    logger: logging.Logger = Depends(get_logger), config=Depends(get_api_config)
):
    """
    Get list of all active interview sessions.
    """
    try:
        active = get_active_sessions()

        sessions_dict = {}
        for session_id, info in active.items():
            sessions_dict[session_id] = SessionSummaryResponse(
                session_id=session_id,
                candidate_name=info.get("candidate_name"),
                job_title=info.get("job_title"),
                questions_asked=info.get("questions_asked", 0),
                total_questions=info.get("total_questions", 0),
                current_average_grade=info.get("current_average_grade", 0.0),
                session_active=info.get("session_active", False),
            )

        return ActiveSessionsResponse(
            active_sessions=sessions_dict,
            total_active=len(sessions_dict),
            max_allowed=config.max_concurrent_sessions,
        )

    except Exception as e:
        logger.error(f"Error getting active sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.delete("/{session_id}")
async def cleanup_interview_session(
    session_id: str, logger: logging.Logger = Depends(get_logger)
):
    """
    Clean up and remove an interview session.
    """
    session = get_interview_session(session_id)
    if not session:
        raise SessionNotFoundException(session_id)

    try:
        cleanup_session(session_id)
        return {"message": f"Session {session_id} cleaned up successfully"}

    except Exception as e:
        logger.error(f"Error cleaning up session: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/{session_id}/transcript/download")
async def download_transcript(
    session_id: str, logger: logging.Logger = Depends(get_logger)
):
    """
    Download the interview transcript file.
    """
    session = get_interview_session(session_id)
    if not session:
        raise SessionNotFoundException(session_id)

    # Check if transcript exists
    transcript_path = os.path.join(session.candidate_dir, "*_transcript.txt")
    import glob

    files = glob.glob(transcript_path)

    if not files:
        raise HTTPException(status_code=404, detail="Transcript not found")

    return FileResponse(
        files[0],
        media_type="text/plain",
        filename=f"{session.candidate_name}_transcript.txt",
    )


@router.get("/{session_id}/candidate-info")
async def get_candidate_info(
    session_id: str, logger: logging.Logger = Depends(get_logger)
):
    """
    Get parsed candidate information from resume.
    Uses the same logic as get_interview_results to find the correct files.
    """
    # First try to get from active session
    session = get_interview_session(session_id)

    if session and session.parsed_resume_data:
        # Return from active session
        return session.parsed_resume_data

    # Use the same lookup logic as get_interview_results
    import glob
    import json

    # Try to parse as integer for database session ID
    try:
        with get_db_session() as db:
            db_session = None

            # Try to parse as integer for database session ID
            try:
                db_session_id = int(session_id)
                db_session = get_session_by_id(db, db_session_id)
            except ValueError:
                # Not a numeric ID, try other methods
                if hasattr(InterviewSession, "interview_session_id"):
                    db_session = (
                        db.query(InterviewSession)
                        .filter(InterviewSession.interview_session_id == session_id)
                        .first()
                    )

                if not db_session:
                    # Try to find by candidate unique_id
                    candidate = get_candidate_by_unique_id(db, session_id)
                    if candidate and candidate.sessions:
                        db_session = max(candidate.sessions, key=lambda s: s.started_at)

            if db_session:
                # Found session in database
                candidate_unique_id = db_session.candidate.unique_id or str(
                    db_session.candidate_id
                )
                interview_session_id = None

                # Try to find the actual interview session ID from directory names
                # Look for directories that match the candidate name
                import re

                candidate_name_pattern = db_session.candidate.name.replace(" ", "_")
                all_dirs = glob.glob(f"out/*_{candidate_name_pattern}")

                if all_dirs:
                    # Extract the session ID from the directory name
                    for dir_path in all_dirs:
                        dir_name = os.path.basename(dir_path)
                        match = re.match(r"^([a-f0-9]{8})_", dir_name)
                        if match:
                            interview_session_id = match.group(1)
                            # Check if this directory has the parsed resume data
                            test_metadata = glob.glob(
                                os.path.join(dir_path, "*_metadata.json")
                            )
                            if test_metadata:
                                candidate_dir = dir_path
                                break

                # Try to find metadata file
                if interview_session_id:
                    candidate_dir = f"out/{interview_session_id}_{db_session.candidate.name.replace(' ', '_')}"
                    if os.path.exists(candidate_dir):
                        # Find the latest metadata file
                        metadata_files = glob.glob(
                            os.path.join(candidate_dir, "*_metadata.json")
                        )
                        if metadata_files:
                            latest_metadata = max(metadata_files, key=os.path.getmtime)
                            try:
                                with open(latest_metadata) as f:
                                    metadata = json.load(f)
                                    # Return the parsed resume data from metadata
                                    if "parsed_resume_data" in metadata:
                                        return metadata["parsed_resume_data"]
                            except Exception as e:
                                logger.warning(f"Failed to load metadata: {e}")

                # Try to find parsed resume file directly
                candidate_dirs = glob.glob(f"out/{candidate_unique_id}_*")
                if not candidate_dirs and interview_session_id:
                    candidate_dirs = glob.glob(f"out/{interview_session_id}_*")

                for candidate_dir in candidate_dirs:
                    # First try parsed_resume.json
                    parsed_resume_files = glob.glob(
                        os.path.join(candidate_dir, "*_parsed_resume.json")
                    )
                    if parsed_resume_files:
                        latest_file = max(parsed_resume_files, key=os.path.getmtime)
                        try:
                            with open(latest_file) as f:
                                data = json.load(f)
                                return data
                        except Exception as e:
                            logger.error(f"Error reading parsed resume file: {e}")

                    # Then try metadata files
                    metadata_files = glob.glob(
                        os.path.join(candidate_dir, "*_metadata.json")
                    )
                    if metadata_files:
                        latest_metadata = max(metadata_files, key=os.path.getmtime)
                        try:
                            with open(latest_metadata) as f:
                                metadata = json.load(f)
                                if "parsed_resume_data" in metadata:
                                    return metadata["parsed_resume_data"]
                        except Exception as e:
                            logger.warning(f"Failed to load metadata: {e}")

    except Exception as e:
        logger.error(f"Error finding candidate info: {e}")

    raise HTTPException(status_code=404, detail="Candidate information not found")
