# Create a new file: validation.py

import os
import re
from typing import Optional, Tuple

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Validation configuration from environment
JD_MIN_LENGTH = int(os.getenv("JD_MIN_LENGTH", "50"))
JD_MAX_LENGTH = int(os.getenv("JD_MAX_LENGTH", "50000"))
RESUME_MIN_LENGTH = int(os.getenv("RESUME_MIN_LENGTH", "100"))
RESUME_MAX_LENGTH = int(os.getenv("RESUME_MAX_LENGTH", "100000"))
CANDIDATE_NAME_MIN_LENGTH = int(os.getenv("CANDIDATE_NAME_MIN_LENGTH", "2"))
CANDIDATE_NAME_MAX_LENGTH = int(os.getenv("CANDIDATE_NAME_MAX_LENGTH", "50"))
FILENAME_MAX_LENGTH = int(os.getenv("FILENAME_MAX_LENGTH", "255"))

# Audio validation configuration
AUDIO_MIN_DURATION = float(os.getenv("AUDIO_MIN_DURATION", "0.5"))
AUDIO_MAX_DURATION = float(os.getenv("AUDIO_MAX_DURATION", "300"))  # 5 minutes
AUDIO_SILENCE_THRESHOLD = float(os.getenv("AUDIO_SILENCE_THRESHOLD", "0.01"))
AUDIO_CLIPPING_THRESHOLD = float(os.getenv("AUDIO_CLIPPING_THRESHOLD", "0.95"))
AUDIO_CLIPPING_MAX_PERCENT = float(os.getenv("AUDIO_CLIPPING_MAX_PERCENT", "0.01"))


class ValidationError(Exception):
    """Custom exception for validation errors"""

    pass


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal and invalid characters"""
    # Remove any path components
    filename = os.path.basename(filename)
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', "_", filename)
    # Limit length
    if len(filename) > FILENAME_MAX_LENGTH:
        name, ext = os.path.splitext(filename)
        max_name_length = FILENAME_MAX_LENGTH - len(ext) - 1
        filename = name[:max_name_length] + ext
    return filename


def validate_job_description(jd_content: str) -> tuple[bool, Optional[str]]:
    """Validate job description content"""
    if not jd_content or len(jd_content.strip()) < JD_MIN_LENGTH:
        return (
            False,
            f"Job description is too short (minimum {JD_MIN_LENGTH} characters)",
        )

    if len(jd_content) > JD_MAX_LENGTH:
        return (
            False,
            f"Job description is too long (maximum {JD_MAX_LENGTH:,} characters)",
        )

    # Check for required sections
    required_keywords = ["responsibilities", "required", "skills"]
    # required_keywords = []
    jd_lower = jd_content.lower()

    missing_sections = []
    for keyword in required_keywords:
        if keyword not in jd_lower:
            missing_sections.append(keyword)

    if missing_sections:
        return False, f"Job description missing sections: {', '.join(missing_sections)}"

    return True, None


def validate_resume(
    resume_content: str, candidate_name: str
) -> tuple[bool, Optional[str]]:
    """Validate resume content"""
    if not resume_content or len(resume_content.strip()) < RESUME_MIN_LENGTH:
        return (
            False,
            f"Resume content is too short (minimum {RESUME_MIN_LENGTH} characters)",
        )

    if len(resume_content) > RESUME_MAX_LENGTH:
        return False, f"Resume is too long (maximum {RESUME_MAX_LENGTH:,} characters)"

    # Validate candidate name
    if not candidate_name or candidate_name.lower() == "unknown":
        return False, "Could not extract valid candidate name from resume"

    # Sanitize candidate name
    name_pattern = (
        rf"^[a-zA-Z\s\'-]{{{CANDIDATE_NAME_MIN_LENGTH},{CANDIDATE_NAME_MAX_LENGTH}}}$"
    )
    if not re.match(name_pattern, candidate_name):
        return (
            False,
            f"Invalid candidate name format (must be {CANDIDATE_NAME_MIN_LENGTH}-{CANDIDATE_NAME_MAX_LENGTH} characters, letters only)",
        )

    return True, None


def validate_audio_quality(audio_data, sample_rate: int) -> tuple[bool, Optional[str]]:
    """Validate recorded audio quality"""
    import numpy as np

    # Check if audio is too short
    duration = len(audio_data) / sample_rate
    if duration < AUDIO_MIN_DURATION:
        return (
            False,
            f"Audio recording too short (minimum {AUDIO_MIN_DURATION} seconds)",
        )

    if duration > AUDIO_MAX_DURATION:
        return (
            False,
            f"Audio recording too long (maximum {AUDIO_MAX_DURATION / 60:.1f} minutes)",
        )

    # Check if audio is silent
    if np.max(np.abs(audio_data)) < AUDIO_SILENCE_THRESHOLD:
        return False, "Audio appears to be silent"

    # Check for clipping
    if (
        np.mean(np.abs(audio_data) > AUDIO_CLIPPING_THRESHOLD)
        > AUDIO_CLIPPING_MAX_PERCENT
    ):
        return False, "Audio appears to be clipping (too loud)"

    return True, None


def validate_llm_response(
    response: str, expected_type: str
) -> tuple[bool, Optional[str]]:
    """Validate LLM API responses"""
    if not response or len(response.strip()) == 0:
        return False, f"Empty {expected_type} response from API"

    if expected_type == "grade":
        try:
            grade = float(response.strip())
            if 0 <= grade <= 10:
                return True, None
            else:
                return False, f"Grade {grade} outside valid range (0-10)"
        except ValueError:
            return False, f"Invalid grade format: {response}"

    elif expected_type == "questions":
        # Check if response contains actual questions
        lines = response.strip().split("\n")
        question_count = sum(
            1
            for line in lines
            if "?" in line
            or any(
                line.strip().lower().startswith(q)
                for q in [
                    "what",
                    "how",
                    "why",
                    "when",
                    "where",
                    "tell",
                    "explain",
                    "describe",
                    "can you",
                    "could you",
                ]
            )
        )

        if question_count == 0:
            return False, "Response does not contain valid questions"

    return True, None


# Backward compatibility alias
validate_openai_response = validate_llm_response

# Usage example:
# from validation import validate_job_description, validate_resume, ValidationError
#
# try:
#     is_valid, error_msg = validate_job_description(jd_content)
#     if not is_valid:
#         raise ValidationError(f"Invalid job description: {error_msg}")
# except ValidationError as e:
#     logger.error(f"Validation failed: {e}")
#     return
