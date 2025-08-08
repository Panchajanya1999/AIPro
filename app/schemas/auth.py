"""
Pydantic schemas for user authentication.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, validator


class UserSignupRequest(BaseModel):
    """Schema for user signup request."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(
        ..., min_length=8, max_length=100, description="User password"
    )
    full_name: str = Field(
        ..., min_length=2, max_length=100, description="User's full name"
    )

    @validator("password")
    def validate_password(self, v):
        """Validate password strength."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v

    @validator("full_name")
    def validate_full_name(self, v):
        """Validate full name."""
        if not v.strip():
            raise ValueError("Full name cannot be empty")
        return v.strip()


class UserLoginRequest(BaseModel):
    """Schema for user login request."""

    email: EmailStr = Field(..., description="User email address")
    password: str = Field(..., min_length=1, description="User password")


class UserResponse(BaseModel):
    """Schema for user response."""

    id: int = Field(..., description="User ID")
    email: str = Field(..., description="User email address")
    full_name: str = Field(..., description="User's full name")
    created_at: str = Field(..., description="Account creation timestamp")
    updated_at: Optional[str] = Field(None, description="Last update timestamp")
    is_active: bool = Field(True, description="Whether user account is active")


class AuthResponse(BaseModel):
    """Schema for authentication response."""

    success: bool = Field(..., description="Whether authentication was successful")
    message: str = Field(..., description="Response message")
    user: Optional[UserResponse] = Field(None, description="User data if successful")
    token: Optional[str] = Field(None, description="Authentication token (future use)")


class AuthError(BaseModel):
    """Schema for authentication error response."""

    success: bool = Field(False, description="Always false for error responses")
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[dict] = Field(None, description="Additional error details")


class EmailCheckRequest(BaseModel):
    """Schema for email availability check."""

    email: EmailStr = Field(..., description="Email to check")


class EmailCheckResponse(BaseModel):
    """Schema for email availability response."""

    available: bool = Field(..., description="Whether email is available")
    message: str = Field(..., description="Response message")
