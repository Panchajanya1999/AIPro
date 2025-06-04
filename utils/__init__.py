# utils/__init__.py

"""
Utility modules for AIPPro Interview System
"""

# Import noise suppressor first to initialize quiet mode
from . import noise_suppressor

from .resource_manager import (
    ResourceManager,
    interview_resources,
    managed_temp_file,
    cleanup_audio_files
)

from .logger_config import setup_logging, quiet_mode

from .validation import (
    ValidationError,
    sanitize_filename,
    validate_job_description,
    validate_resume,
    validate_audio_quality,
    validate_llm_response,
    validate_openai_response  # Backward compatibility
)

from .noise_suppressor import (
    suppress_stdout_stderr,
    suppress_specific_warnings,
    quiet_chromadb,
    quiet_whisper,
    quiet_edge_tts
)

__all__ = [
    'ResourceManager',
    'interview_resources',
    'managed_temp_file',
    'cleanup_audio_files',
    'setup_logging',
    'quiet_mode',
    'ValidationError',
    'sanitize_filename',
    'validate_job_description',
    'validate_resume',
    'validate_audio_quality',
    'validate_llm_response',
    'validate_openai_response',  # Backward compatibility
    'suppress_stdout_stderr',
    'suppress_specific_warnings',
    'quiet_chromadb',
    'quiet_whisper',
    'quiet_edge_tts'
]
