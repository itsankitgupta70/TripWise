"""Pydantic v2 request and response schemas for authentication and guest sessions."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ============================================================================
# Registration
# ============================================================================


class RegisterRequest(BaseModel):
    """User registration request payload."""

    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=120)

    @field_validator("password", mode="after")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        """Ensure password meets minimum security requirements."""
        if not any(c.isupper() for c in value):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in value):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in value):
            raise ValueError("Password must contain at least one digit")
        return value


class RegisterResponse(BaseModel):
    """Response after successful registration."""

    user: "UserPublic"
    message: str = "Registration successful"


# ============================================================================
# Login
# ============================================================================


class LoginRequest(BaseModel):
    """User login request payload."""

    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=1)


class LoginResponse(BaseModel):
    """Response after successful login."""

    user: "UserPublic"
    message: str = "Login successful"


# ============================================================================
# User
# ============================================================================


class UserPublic(BaseModel):
    """Public user information (no sensitive fields)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    role: str
    created_at: datetime


class AuthStatusResponse(BaseModel):
    """Current authentication status."""

    authenticated: bool
    user: UserPublic | None = None
    is_guest: bool = False
    guest_id: UUID | None = None


# ============================================================================
# Guest Session
# ============================================================================


class GuestSessionResponse(BaseModel):
    """Guest session information."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    expires_at: datetime
    is_guest: bool = True


class GuestMigrationRequest(BaseModel):
    """Request to migrate guest trips to a registered account."""

    # No fields needed - guest session is determined from cookie
    pass


class GuestMigrationResponse(BaseModel):
    """Response after migrating guest trips to account."""

    message: str
    trips_migrated: int
    trips_preserved: list[UUID] = Field(default_factory=list)


# ============================================================================
# CSRF
# ============================================================================


class CsrfTokenResponse(BaseModel):
    """CSRF token for state-changing requests."""

    csrf_token: str
    expires_at: datetime


# ============================================================================
# Token Refresh
# ============================================================================


class TokenRefreshResponse(BaseModel):
    """Response after successful token refresh."""

    message: str = "Token refreshed successfully"


# ============================================================================
# Logout
# ============================================================================


class LogoutResponse(BaseModel):
    """Response after logout."""

    message: str = "Logged out successfully"


# ============================================================================
# Error Responses
# ============================================================================


class AuthErrorResponse(BaseModel):
    """Structured authentication error response."""

    error: str
    message: str
    details: list[Any] = Field(default_factory=list)


# Update forward references
RegisterResponse.model_rebuild()
LoginResponse.model_rebuild()
