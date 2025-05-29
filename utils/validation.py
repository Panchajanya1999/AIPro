# Create a new file: validation.py

import re
import os
from typing import Tuple, Optional

class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass

def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal and invalid characters"""
    # Remove any path components
    filename = os.path.basename(filename)
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Limit length
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:250] + ext
    return filename

def validate_job_description(jd_content: str) -> Tuple[bool, Optional[str]]:
    """Validate job description content"""
    if not jd_content or len(jd_content.strip()) < 50:
        return False, "Job description is too short (minimum 50 characters)"
    
    if len(jd_content) > 50000:
        return False, "Job description is too long (maximum 50,000 characters)"
    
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

def validate_resume(resume_content: str, candidate_name: str) -> Tuple[bool, Optional[str]]:
    """Validate resume content"""
    if not resume_content or len(resume_content.strip()) < 100:
        return False, "Resume content is too short (minimum 100 characters)"
    
    if len(resume_content) > 100000:
        return False, "Resume is too long (maximum 100,000 characters)"
    
    # Validate candidate name
    if not candidate_name or candidate_name.lower() == "unknown":
        return False, "Could not extract valid candidate name from resume"
    
    # Sanitize candidate name
    if not re.match(r'^[a-zA-Z\s\'-]{2,50}$', candidate_name):
        return False, "Invalid candidate name format"
    
    return True, None

def validate_audio_quality(audio_data, sample_rate: int) -> Tuple[bool, Optional[str]]:
    """Validate recorded audio quality"""
    import numpy as np
    
    # Check if audio is too short
    duration = len(audio_data) / sample_rate
    if duration < 0.5:
        return False, "Audio recording too short (minimum 0.5 seconds)"
    
    if duration > 300:  # 5 minutes
        return False, "Audio recording too long (maximum 5 minutes)"
    
    # Check if audio is silent
    if np.max(np.abs(audio_data)) < 0.01:
        return False, "Audio appears to be silent"
    
    # Check for clipping
    clipping_threshold = 0.95
    if np.mean(np.abs(audio_data) > clipping_threshold) > 0.01:
        return False, "Audio appears to be clipping (too loud)"
    
    return True, None

def validate_openai_response(response: str, expected_type: str) -> Tuple[bool, Optional[str]]:
    """Validate OpenAI API responses"""
    if not response or len(response.strip()) == 0:
        return False, f"Empty {expected_type} response from API"
    
    if expected_type == "grade":
        try:
            grade = int(response.strip())
            if 0 <= grade <= 10:
                return True, None
            else:
                return False, f"Grade {grade} outside valid range (0-10)"
        except ValueError:
            return False, f"Invalid grade format: {response}"
    
    elif expected_type == "questions":
        # Check if response contains actual questions
        lines = response.strip().split('\n')
        question_count = sum(1 for line in lines if '?' in line or any(
            line.strip().lower().startswith(q) for q in 
            ["what", "how", "why", "when", "where", "tell", "explain", "describe", "can you", "could you"]
        ))
        
        if question_count == 0:
            return False, "Response does not contain valid questions"
    
    return True, None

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