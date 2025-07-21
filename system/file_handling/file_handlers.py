# system/file_handlers.py

import logging
import os
import re
from typing import Optional

import pdfplumber

from utils import (
    ValidationError,
    sanitize_filename,
    suppress_specific_warnings,
    validate_job_description,
    validate_resume,
)


class FileHandler:
    """Handles reading and parsing of job descriptions and resumes."""

    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize FileHandler with logger.

        Args:
            logger: Logger instance for logging operations
        """
        self.logger = logger or logging.getLogger(__name__)

    def read_job_description(self, file_path: str) -> tuple[str, str]:
        """
        Read job description from a text file and extract job title.

        Args:
            file_path: Path to the job description file

        Returns:
            Tuple of (job_description_content, job_title)

        Raises:
            FileNotFoundError: If file doesn't exist
            ValidationError: If job description is invalid
        """
        try:
            self.logger.info(f"Reading job description from: {file_path}")

            with open(file_path, encoding="utf-8") as f:
                content = f.read().strip()

            # Validate job description
            is_valid, error_msg = validate_job_description(content)
            if not is_valid:
                raise ValidationError(f"Invalid job description: {error_msg}")

            # Extract job title
            job_title_match = re.search(r"Job Title:\s*(.+)", content, re.IGNORECASE)
            job_title = (
                job_title_match.group(1).strip() if job_title_match else "Unknown"
            )

            # Sanitize job title for safe file naming
            job_title = sanitize_filename(job_title)

            self.logger.info(
                f"Successfully read job description. Job title: {job_title}"
            )
            return content, job_title

        except FileNotFoundError:
            self.logger.error(f"Job description file not found: {file_path}")
            raise
        except ValidationError as e:
            self.logger.error(f"Job description validation failed: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error reading job description: {e}")
            raise

    def read_resume(self, file_path: str) -> tuple[str, str]:
        """
        Read resume from a PDF file and extract candidate name.

        Args:
            file_path: Path to the resume PDF file

        Returns:
            Tuple of (resume_content, candidate_name)

        Raises:
            FileNotFoundError: If file doesn't exist
            ValidationError: If resume is invalid
            ValueError: If no text could be extracted from PDF
        """
        try:
            self.logger.info(f"Reading resume from: {file_path}")

            with suppress_specific_warnings(), pdfplumber.open(file_path) as pdf:
                text = ""
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text

                if not text.strip():
                    raise ValueError("No text could be extracted from the PDF.")

            # Extract candidate name
            candidate_name = self._extract_candidate_name(text)

            # Validate resume
            is_valid, error_msg = validate_resume(text.strip(), candidate_name)
            if not is_valid:
                raise ValidationError(f"Invalid resume: {error_msg}")

            # Sanitize candidate name for safe file naming
            candidate_name = sanitize_filename(candidate_name)

            self.logger.info(f"Successfully read resume. Candidate: {candidate_name}")
            return text.strip(), candidate_name

        except FileNotFoundError:
            self.logger.error(f"Resume file not found: {file_path}")
            raise
        except ValidationError as e:
            self.logger.error(f"Resume validation failed: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Error reading resume PDF: {e}")
            raise

    def _extract_candidate_name(self, resume_text: str) -> str:
        """
        Extract candidate name from resume text using various patterns.

        Args:
            resume_text: The full text content of the resume

        Returns:
            Extracted candidate name or "Unknown" if not found
        """
        # Try different patterns to extract name
        patterns = [
            r"Name:\s*([A-Za-z\s\'-]+?)(?:\s*[\n\r]|$)",
            r"Full Name:\s*([A-Za-z\s\'-]+?)(?:\s*[\n\r]|$)",
            r"Candidate Name:\s*([A-Za-z\s\'-]+?)(?:\s*[\n\r]|$)",
            r"^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)",  # Name at the beginning
            # More flexible pattern for names at the start
            r"^([A-Z][a-zA-Z]*(?:\s+[A-Z][a-zA-Z]*)+)(?:\s*[\n\r])",
            # Pattern to catch names before email or contact info
            r"^([A-Z][a-zA-Z]*(?:\s+[A-Z][a-zA-Z]*)+)(?=\s*[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,})",
        ]

        for pattern in patterns:
            match = re.search(pattern, resume_text, re.IGNORECASE | re.MULTILINE)
            if match:
                name = match.group(1).strip()
                # Clean up the name - remove newlines and extra whitespace
                name = re.sub(
                    r"\s+", " ", name.replace("\n", " ").replace("\r", " ")
                ).strip()
                
                # Additional validation: exclude names that look like email parts
                if self._is_valid_name(name):
                    self.logger.debug(f"Extracted candidate name: {name}")
                    return name

        # If no pattern matches, try to get the first line
        first_line = resume_text.split("\n")[0].strip()
        # Clean up the first line too
        first_line = re.sub(
            r"\s+", " ", first_line.replace("\n", " ").replace("\r", " ")
        ).strip()

        # Check if first line looks like a name (contains only letters and spaces)
        if (
            first_line
            and re.match(r"^[a-zA-Z\s\'-]+$", first_line)
            and len(first_line.split()) <= 4
            and self._is_valid_name(first_line)
        ):
            self.logger.debug(f"Using first line as name: {first_line}")
            return first_line

        self.logger.warning("Could not extract candidate name from resume")
        return "Unknown"
    
    def _is_valid_name(self, name: str) -> bool:
        """
        Validate if the extracted text is a valid name.
        
        Args:
            name: The extracted name candidate
            
        Returns:
            True if valid name, False otherwise
        """
        if not name or len(name) < 2:
            return False
            
        name_lower = name.lower().strip()
        
        # Exclude common email parts that might be mistaken for names
        email_parts = ['me', 'email', 'contact', 'info', 'admin', 'hello', 'hi']
        if name_lower in email_parts:
            return False
            
        # Exclude if it looks like an email address
        if '@' in name or '.' in name_lower and len(name.split('.')) > 2:
            return False
            
        # Exclude single words that are too short or common words
        words = name.split()
        if len(words) == 1 and len(name_lower) <= 2:
            return False
            
        # Basic validation - should contain at least 2 characters and not be "unknown"
        return name_lower != "unknown"

    def validate_file_exists(self, file_path: str) -> bool:
        """
        Check if a file exists.

        Args:
            file_path: Path to check

        Returns:
            True if file exists, False otherwise
        """
        exists = os.path.exists(file_path)
        if not exists:
            self.logger.warning(f"File does not exist: {file_path}")
        return exists

    def read_text_file(self, file_path: str) -> str:
        """
        Generic method to read any text file.

        Args:
            file_path: Path to the text file

        Returns:
            Content of the file

        Raises:
            FileNotFoundError: If file doesn't exist
        """
        try:
            with open(file_path, encoding="utf-8") as f:
                content = f.read().strip()
            self.logger.debug(f"Read {len(content)} characters from {file_path}")
            return content
        except FileNotFoundError:
            self.logger.error(f"Text file not found: {file_path}")
            raise
        except Exception as e:
            self.logger.error(f"Error reading text file {file_path}: {e}")
            raise
