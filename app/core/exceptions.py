# app/core/exceptions.py

from typing import Any, Optional

from fastapi import HTTPException, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AIPProAPIException(HTTPException):
    """Base exception for AIPPro API"""

    def __init__(
        self,
        status_code: int,
        detail: str,
        error_code: Optional[str] = None,
        headers: Optional[dict[str, Any]] = None,
    ):
        super().__init__(status_code=status_code, detail=detail, headers=headers)
        self.error_code = error_code


# Specific exceptions
class SessionNotFoundException(AIPProAPIException):
    """Raised when interview session is not found"""

    def __init__(self, session_id: str):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Interview session '{session_id}' not found",
            error_code="SESSION_NOT_FOUND",
        )


class SessionLimitExceededException(AIPProAPIException):
    """Raised when max concurrent sessions limit is exceeded"""

    def __init__(self, limit: int):
        super().__init__(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Maximum concurrent sessions limit ({limit}) exceeded",
            error_code="SESSION_LIMIT_EXCEEDED",
        )


class InvalidFileTypeException(AIPProAPIException):
    """Raised when uploaded file type is invalid"""

    def __init__(self, file_type: str, allowed_types: list):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type '{file_type}'. Allowed types: {', '.join(allowed_types)}",
            error_code="INVALID_FILE_TYPE",
        )


class FileSizeLimitException(AIPProAPIException):
    """Raised when uploaded file exceeds size limit"""

    def __init__(self, size: int, limit: int):
        super().__init__(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size ({size} bytes) exceeds limit ({limit} bytes)",
            error_code="FILE_SIZE_EXCEEDED",
        )


class AudioProcessingException(AIPProAPIException):
    """Raised when audio processing fails"""

    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Audio processing failed: {detail}",
            error_code="AUDIO_PROCESSING_FAILED",
        )


class LLMException(AIPProAPIException):
    """Raised when LLM operations fail"""

    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"LLM service error: {detail}",
            error_code="LLM_SERVICE_ERROR",
        )


class DatabaseException(AIPProAPIException):
    """Raised when database operations fail"""

    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database error: {detail}",
            error_code="DATABASE_ERROR",
        )


# Exception handlers for FastAPI
async def custom_exception_handler(request, exc: AIPProAPIException):
    """Handle custom AIPPro exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.error_code or "API_ERROR",
                "message": exc.detail,
                "status_code": exc.status_code,
            }
        },
    )


async def validation_exception_handler(request, exc: RequestValidationError):
    """Handle request validation errors"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Invalid request data",
                "details": exc.errors(),
                "status_code": status.HTTP_422_UNPROCESSABLE_ENTITY,
            }
        },
    )


async def http_exception_handler(request, exc: StarletteHTTPException):
    """Handle generic HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": "HTTP_ERROR",
                "message": exc.detail,
                "status_code": exc.status_code,
            }
        },
    )


async def general_exception_handler(request, exc: Exception):
    """Handle unexpected exceptions"""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            }
        },
    )
