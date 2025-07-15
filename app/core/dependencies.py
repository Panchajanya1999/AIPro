# app/core/dependencies.py

import logging
import os
from functools import lru_cache
from typing import Any, Optional

import whisper

# Import API config
from app.core.config import api_settings

# Import existing system components
from config import config as system_config
from system.interview.interview_session import InterviewSession
from system.llm_providers.llm_provider import get_llm_client as _get_llm_provider
from utils import quiet_whisper, setup_logging

# Setup logging
logger = setup_logging(logging.INFO)

# Global instances cache
_whisper_model = None
_llm_client = None
_active_sessions: dict[str, InterviewSession] = {}


@lru_cache
def get_whisper_model():
    """Get or initialize Whisper model (cached)"""
    global _whisper_model
    if _whisper_model is None:
        logger.info(f"Loading Whisper model: {system_config.whisper_model}")
        with quiet_whisper():
            _whisper_model = whisper.load_model(system_config.whisper_model)
    return _whisper_model


@lru_cache
def get_llm_client():
    """Get or initialize LLM client (cached)"""
    global _llm_client
    if _llm_client is None:
        logger.info(f"Initializing LLM provider: {system_config.llm_provider}")
        _llm_client = _get_llm_provider(logger=logger)
    return _llm_client


def get_interview_session(
    session_id: Optional[str] = None,
) -> Optional[InterviewSession]:
    """Get an active interview session by ID"""
    if session_id and session_id in _active_sessions:
        return _active_sessions[session_id]
    return None


def create_interview_session() -> InterviewSession:
    """Create a new interview session"""
    # Check max concurrent sessions
    if len(_active_sessions) >= api_settings.max_concurrent_sessions:
        # Remove oldest session
        oldest_id = next(iter(_active_sessions))
        cleanup_session(oldest_id)

    # Create new session
    session = InterviewSession(
        config=system_config,
        llm_client=get_llm_client(),
        whisper_model=get_whisper_model(),
        logger=logger,
    )

    # Generate a temporary session ID (will be replaced by candidate_id)
    temp_id = f"session_{len(_active_sessions) + 1}"
    _active_sessions[temp_id] = session

    return session


def store_session(session_id: str, session: InterviewSession):
    """Store an interview session with a specific ID"""
    # Clean up old session if exists
    if session_id in _active_sessions:
        cleanup_session(session_id)

    _active_sessions[session_id] = session


def cleanup_session(session_id: str):
    """Clean up an interview session"""
    if session_id in _active_sessions:
        session = _active_sessions[session_id]
        try:
            session.cleanup()
        except Exception as e:
            logger.error(f"Error cleaning up session {session_id}: {e}")
        del _active_sessions[session_id]


def get_active_sessions() -> dict[str, Any]:
    """Get information about active sessions"""
    return {
        session_id: {
            "candidate_name": session.candidate_name,
            "job_title": session.job_title,
            "questions_asked": len(session.question_response_pairs),
            "total_questions": len(session.questions),
            "session_active": session.session_start_time is not None,
        }
        for session_id, session in _active_sessions.items()
    }


def cleanup_all_sessions():
    """Clean up all active sessions (for shutdown)"""
    session_ids = list(_active_sessions.keys())
    for session_id in session_ids:
        cleanup_session(session_id)


def save_uploaded_file(file_content: bytes, filename: str, subfolder: str = "") -> str:
    """Save an uploaded file to temp directory"""
    # Create temp directory if needed
    upload_dir = os.path.join(api_settings.temp_upload_dir, subfolder)
    os.makedirs(upload_dir, exist_ok=True)

    # Save file
    file_path = os.path.join(upload_dir, filename)
    with open(file_path, "wb") as f:
        f.write(file_content)

    return file_path


def cleanup_temp_file(file_path: str):
    """Clean up a temporary file"""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.debug(f"Cleaned up temp file: {file_path}")
    except Exception as e:
        logger.error(f"Error cleaning up file {file_path}: {e}")


# Dependency injection functions for FastAPI
async def get_system_config():
    """Dependency to get system configuration"""
    return system_config


async def get_api_config():
    """Dependency to get API configuration"""
    return api_settings


async def get_logger():
    """Dependency to get logger instance"""
    return logger
