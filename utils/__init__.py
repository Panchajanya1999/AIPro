# utils/__init__.py

"""
Utility modules for AIPPro Interview System
"""

# Import noise suppressor first to initialize quiet mode
from .audio import noise_suppressor
from .audio.noise_suppressor import (
    quiet_chromadb,
    quiet_edge_tts,
    quiet_whisper,
    suppress_specific_warnings,
    suppress_stdout_stderr,
)
from .logging.logger_config import quiet_mode, setup_logging
from .resources.resource_manager import (
    ResourceManager,
    cleanup_audio_files,
    interview_resources,
    managed_temp_file,
)
from .validation.validation import (
    ValidationError,
    sanitize_filename,
    validate_audio_quality,
    validate_job_description,
    validate_llm_response,
    validate_openai_response,  # Backward compatibility
    validate_resume,
)

__all__ = [
    "ResourceManager",
    "ValidationError",
    "cleanup_audio_files",
    "interview_resources",
    "managed_temp_file",
    "quiet_chromadb",
    "quiet_edge_tts",
    "quiet_mode",
    "quiet_whisper",
    "sanitize_filename",
    "setup_logging",
    "suppress_specific_warnings",
    "suppress_stdout_stderr",
    "validate_audio_quality",
    "validate_job_description",
    "validate_llm_response",
    "validate_openai_response",  # Backward compatibility
    "validate_resume",
]
