"""
Authentication API endpoints.
"""

import logging
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, status

from app.schemas.auth import (
    AuthError,
    AuthResponse,
    EmailCheckRequest,
    EmailCheckResponse,
    UserLoginRequest,
    UserResponse,
    UserSignupRequest,
)
from system.database.cloudflare_d1 import get_d1_client

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/signup", response_model=AuthResponse)
async def signup(request: UserSignupRequest) -> AuthResponse:
    """
    Register a new user account.
    
    - **email**: Valid email address (must be unique)
    - **password**: Password (min 8 chars, must contain uppercase, lowercase, digit)
    - **full_name**: User's full name
    
    Returns:
        AuthResponse with user data if successful
    """
    try:
        d1_client = get_d1_client()

        # Check if email already exists
        existing_user = await d1_client.get_user_by_email(request.email)
        if existing_user:
            return AuthResponse(
                success=False,
                message="Email already registered",
                user=None
            )

        # Create new user
        user_data = await d1_client.create_user(
            email=request.email,
            password=request.password,
            full_name=request.full_name
        )

        if not user_data:
            return AuthResponse(
                success=False,
                message="Failed to create user account",
                user=None
            )

        # Convert to UserResponse
        user_response = UserResponse(
            id=user_data["id"],
            email=user_data["email"],
            full_name=user_data["full_name"],
            created_at=user_data["created_at"],
            updated_at=user_data.get("updated_at"),
            is_active=user_data.get("is_active", True)
        )

        logger.info(f"User signup successful: {request.email}")
        return AuthResponse(
            success=True,
            message="Account created successfully",
            user=user_response
        )

    except ValueError as e:
        logger.warning(f"Signup validation error: {e}")
        return AuthResponse(
            success=False,
            message=str(e),
            user=None
        )
    except Exception as e:
        logger.error(f"Signup error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/login", response_model=AuthResponse)
async def login(request: UserLoginRequest) -> AuthResponse:
    """
    Authenticate user with email and password.
    
    - **email**: User's email address
    - **password**: User's password
    
    Returns:
        AuthResponse with user data if successful
    """
    try:
        d1_client = get_d1_client()

        # Authenticate user
        user_data = await d1_client.authenticate_user(
            email=request.email,
            password=request.password
        )

        if not user_data:
            return AuthResponse(
                success=False,
                message="Invalid email or password",
                user=None
            )

        # Update user activity
        await d1_client.update_user_activity(user_data["id"])

        # Convert to UserResponse
        user_response = UserResponse(
            id=user_data["id"],
            email=user_data["email"],
            full_name=user_data["full_name"],
            created_at=user_data["created_at"],
            updated_at=user_data.get("updated_at"),
            is_active=user_data.get("is_active", True)
        )

        logger.info(f"User login successful: {request.email}")
        return AuthResponse(
            success=True,
            message="Login successful",
            user=user_response
        )

    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/check-email", response_model=EmailCheckResponse)
async def check_email_availability(request: EmailCheckRequest) -> EmailCheckResponse:
    """
    Check if an email address is available for registration.
    
    - **email**: Email address to check
    
    Returns:
        EmailCheckResponse indicating availability
    """
    try:
        d1_client = get_d1_client()

        email_exists = await d1_client.check_email_exists(request.email)

        return EmailCheckResponse(
            available=not email_exists,
            message="Email available" if not email_exists else "Email already registered"
        )

    except Exception as e:
        logger.error(f"Email check error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/health")
async def auth_health_check() -> Dict[str, Any]:
    """
    Health check endpoint for authentication service.
    
    Returns:
        Service status information
    """
    try:
        d1_client = get_d1_client()

        # Test database connection with a simple query
        result = await d1_client.execute_query("SELECT 1 as test")
        db_healthy = result.get("success", False)

        return {
            "status": "healthy" if db_healthy else "unhealthy",
            "service": "authentication",
            "database": "healthy" if db_healthy else "unhealthy",
            "timestamp": "now"
        }

    except Exception as e:
        logger.error(f"Auth health check failed: {e}")
        return {
            "status": "unhealthy",
            "service": "authentication",
            "database": "unhealthy",
            "error": str(e),
            "timestamp": "now"
        }
