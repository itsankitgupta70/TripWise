"""Authentication and session management service."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher, exceptions as argon2_exceptions
from fastapi import HTTPException, Request, Response, status
from sqlalchemy import select, and_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.guest import GuestSession
from app.models.trip import Trip
from app.models.user import RefreshToken, User

settings = get_settings()
ph = PasswordHasher()


# ============================================================================
# Password Hashing (Argon2id)
# ============================================================================


def hash_password(password: str) -> str:
    """Hash a password using Argon2id."""
    return ph.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against a hash using Argon2id."""
    try:
        ph.verify(password_hash, password)
        return True
    except argon2_exceptions.VerifyMismatchError:
        return False
    except argon2_exceptions.VerificationError:
        return False


def needs_rehash(password_hash: str) -> bool:
    """Check if a password hash needs rehashing."""
    return ph.check_needs_rehash(password_hash)


# ============================================================================
# JWT Token Management
# ============================================================================


def create_access_token(user_id: UUID, email: str, role: str) -> str:
    """Create a short-lived JWT access token."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)

    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": expire,
        "jti": str(uuid4()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token() -> tuple[str, str]:
    """Create a cryptographically secure refresh token.

    Returns:
        Tuple of (raw_token, token_hash) - raw_token is sent to client,
        token_hash is stored in database.
    """
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    return raw_token, token_hash


def hash_token(token: str) -> str:
    """Hash a token for storage."""
    return hashlib.sha256(token.encode()).hexdigest()


def decode_access_token(token: str) -> dict[str, Any] | None:
    """Decode and validate a JWT access token."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
        if payload.get("type") != "access":
            return None
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


# ============================================================================
# Guest Session Management
# ============================================================================


def create_guest_session_token() -> tuple[str, str]:
    """Create a cryptographically secure guest session token.

    Returns:
        Tuple of (raw_token, token_hash) - raw_token is sent to client,
        token_hash is stored in database.
    """
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    return raw_token, token_hash


def create_guest_session(db: Session) -> tuple[GuestSession, str]:
    """Create a new guest session.

    Returns:
        Tuple of (GuestSession, raw_token) - raw_token is sent to client.
    """
    raw_token, token_hash = create_guest_session_token()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=settings.guest_session_expire_days)

    guest_session = GuestSession(
        token_hash=token_hash,
        expires_at=expires_at,
        created_at=now,
        last_active_at=now,
    )
    db.add(guest_session)
    db.commit()
    db.refresh(guest_session)

    return guest_session, raw_token


def validate_guest_session(db: Session, token: str) -> GuestSession | None:
    """Validate a guest session token and return the session if valid."""
    token_hash = hash_token(token)
    now = datetime.now(timezone.utc)

    guest_session = db.execute(
        select(GuestSession).where(
            and_(
                GuestSession.token_hash == token_hash,
                GuestSession.expires_at > now,
            )
        )
    ).scalar_one_or_none()

    if guest_session:
        # Update last active timestamp
        guest_session.last_active_at = now
        db.commit()

    return guest_session


def get_guest_session_by_id(db: Session, guest_id: UUID) -> GuestSession | None:
    """Get a guest session by ID."""
    now = datetime.now(timezone.utc)
    return db.execute(
        select(GuestSession).where(
            and_(
                GuestSession.id == guest_id,
                GuestSession.expires_at > now,
            )
        )
    ).scalar_one_or_none()


# ============================================================================
# User Authentication
# ============================================================================


def register_user(db: Session, email: str, password: str, full_name: str) -> User:
    """Register a new user."""
    # Check for existing email
    existing = db.execute(
        select(User).where(User.email == email.lower())
    ).scalar_one_or_none()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # Validate password strength
    validate_password_strength(password)

    # Create user
    password_hash = hash_password(password)
    user = User(
        email=email.lower(),
        password_hash=password_hash,
        full_name=full_name.strip(),
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Authenticate a user by email and password."""
    user = db.execute(
        select(User).where(User.email == email.lower())
    ).scalar_one_or_none()

    if not user:
        # Use constant-time comparison to prevent timing attacks
        verify_password(password, hash_password(password))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled.",
        )

    if not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )

    # Rehash password if needed (Argon2 parameters may have changed)
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
        db.commit()

    return user


def validate_password_strength(password: str) -> None:
    """Validate password meets security requirements."""
    errors = []

    if len(password) < settings.password_min_length:
        errors.append(f"Password must be at least {settings.password_min_length} characters")

    if settings.password_require_uppercase and not any(c.isupper() for c in password):
        errors.append("Password must contain at least one uppercase letter")

    if settings.password_require_lowercase and not any(c.islower() for c in password):
        errors.append("Password must contain at least one lowercase letter")

    if settings.password_require_digit and not any(c.isdigit() for c in password):
        errors.append("Password must contain at least one digit")

    if settings.password_require_special and not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
        errors.append("Password must contain at least one special character")

    if errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="; ".join(errors),
        )


# ============================================================================
# Session & Token Management
# ============================================================================


def create_user_session(db: Session, user: User) -> tuple[str, RefreshToken]:
    """Create a new refresh token for a user.

    Returns:
        Tuple of (raw_token, RefreshToken) - raw_token is sent to client.
    """
    raw_token, token_hash = create_refresh_token()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)

    refresh_token = RefreshToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
        created_at=now,
    )
    db.add(refresh_token)
    db.commit()
    db.refresh(refresh_token)

    return raw_token, refresh_token


def validate_refresh_token(db: Session, token: str) -> RefreshToken | None:
    """Validate a refresh token and check for reuse detection."""
    token_hash = hash_token(token)
    now = datetime.now(timezone.utc)

    refresh_token = db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).scalar_one_or_none()

    if not refresh_token:
        return None

    # Check if revoked (potential reuse attack)
    if refresh_token.revoked_at:
        # Revoke all tokens for this user (potential attack)
        db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == refresh_token.user_id,
                RefreshToken.revoked_at.is_(None),
            )
        )
        for rt in db.scalars(
            select(RefreshToken).where(
                RefreshToken.user_id == refresh_token.user_id,
                RefreshToken.revoked_at.is_(None),
            )
        ).all():
            rt.revoked_at = now
        db.commit()
        return None

    # Check if expired
    if refresh_token.expires_at < now:
        return None

    return refresh_token


def revoke_refresh_token(db: Session, token: str) -> bool:
    """Revoke a refresh token."""
    token_hash = hash_token(token)
    now = datetime.now(timezone.utc)

    refresh_token = db.execute(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    ).scalar_one_or_none()

    if refresh_token and not refresh_token.revoked_at:
        refresh_token.revoked_at = now
        db.commit()
        return True

    return False


def revoke_all_user_tokens(db: Session, user_id: UUID) -> int:
    """Revoke all refresh tokens for a user."""
    now = datetime.now(timezone.utc)
    result = db.execute(
        select(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
    ).scalars().all()

    count = 0
    for rt in result:
        rt.revoked_at = now
        count += 1

    if count > 0:
        db.commit()

    return count


# ============================================================================
# Guest to User Migration
# ============================================================================


def migrate_guest_trips_to_user(
    db: Session, guest_session: GuestSession, user: User
) -> tuple[int, list[UUID]]:
    """Migrate all trips from a guest session to a registered user.

    Returns:
        Tuple of (trips_migrated, trip_ids)
    """
    now = datetime.now(timezone.utc)

    # Get all guest trips
    guest_trips = db.execute(
        select(Trip).where(Trip.guest_session_id == guest_session.id)
    ).scalars().all()

    trip_ids: list[UUID] = []
    for trip in guest_trips:
        trip.user_id = user.id
        trip.guest_session_id = None
        trip_ids.append(trip.id)

    # Invalidate guest session
    guest_session.expires_at = now

    db.commit()

    return len(trip_ids), trip_ids


# ============================================================================
# Cookie Management
# ============================================================================


def set_auth_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
    guest_token: str | None = None,
) -> None:
    """Set authentication cookies on the response."""
    # Access token cookie (short-lived, for API requests)
    response.set_cookie(
        key="access_token",
        value=access_token,
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax" if not settings.is_production else "strict",
        path="/",
    )

    # Refresh token cookie (long-lived, for token refresh)
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax" if not settings.is_production else "strict",
        path="/api/v1/auth",
    )

    # Guest token cookie (if provided)
    if guest_token:
        response.set_cookie(
            key="guest_token",
            value=guest_token,
            max_age=settings.guest_session_expire_days * 24 * 60 * 60,
            httponly=True,
            secure=settings.secure_cookies,
            samesite="lax" if not settings.is_production else "strict",
            path="/",
        )


def set_guest_cookie(response: Response, guest_token: str) -> None:
    """Set guest session cookie."""
    response.set_cookie(
        key="guest_token",
        value=guest_token,
        max_age=settings.guest_session_expire_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax" if not settings.is_production else "strict",
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    """Clear all authentication cookies."""
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/api/v1/auth")
    response.delete_cookie(key="guest_token", path="/")


def clear_guest_cookie(response: Response) -> None:
    """Clear guest session cookie."""
    response.delete_cookie(key="guest_token", path="/")


def get_token_from_cookie(request: Request, token_type: str) -> str | None:
    """Get a token from the request cookies."""
    return request.cookies.get(token_type)
