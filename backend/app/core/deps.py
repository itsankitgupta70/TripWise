"""FastAPI dependencies for authentication, authorization, and ownership verification."""

from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.guest import GuestSession
from app.models.trip import Trip
from app.models.user import User
from app.services.auth_service import (
    decode_access_token,
    get_token_from_cookie,
    validate_guest_session,
    validate_refresh_token,
)

# ============================================================================
# Current User / Guest Dependencies
# ============================================================================


def get_current_user_optional(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> User | None:
    """Get the current authenticated user if available, otherwise None.

    Does not raise an exception if not authenticated.
    """
    access_token = get_token_from_cookie(request, "access_token")

    if not access_token:
        return None

    payload = decode_access_token(access_token)
    if not payload:
        return None

    user_id = payload.get("sub")
    if not user_id:
        return None

    user = db.get(User, UUID(user_id))
    if not user or not user.is_active:
        return None

    return user


def get_current_user(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Get the current authenticated user.

    Raises:
        HTTPException: 401 if not authenticated.
    """
    access_token = get_token_from_cookie(request, "access_token")

    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
        )

    payload = decode_access_token(access_token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload.",
        )

    user = db.get(User, UUID(user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled.",
        )

    return user


def require_admin(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Require an authenticated user with the administrator role."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required.",
        )
    return user


def get_guest_session_optional(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> GuestSession | None:
    """Get the current guest session if available, otherwise None."""
    guest_token = get_token_from_cookie(request, "guest_token")

    if not guest_token:
        return None

    return validate_guest_session(db, guest_token)


def get_guest_session(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> GuestSession:
    """Get the current guest session.

    Raises:
        HTTPException: 401 if not a valid guest session.
    """
    guest_token = get_token_from_cookie(request, "guest_token")

    if not guest_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No guest session found.",
        )

    guest_session = validate_guest_session(db, guest_token)

    if not guest_session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Guest session expired or invalid.",
        )

    return guest_session


# ============================================================================
# Owner Context (User OR Guest)
# ============================================================================


class OwnerContext:
    """Context for the current owner (user or guest)."""

    def __init__(
        self,
        user: User | None = None,
        guest_session: GuestSession | None = None,
    ):
        if user is None and guest_session is None:
            raise ValueError("OwnerContext requires either user or guest_session")
        if user is not None and guest_session is not None:
            raise ValueError("OwnerContext cannot have both user and guest_session")

        self.user = user
        self.guest_session = guest_session
        self.is_authenticated = user is not None
        self.is_guest = guest_session is not None

    @property
    def id(self) -> UUID:
        """Get the ID of the owner (user or guest)."""
        if self.user:
            return self.user.id
        if self.guest_session:
            return self.guest_session.id
        raise ValueError("No owner available")

    def owns_trip(self, trip: Trip) -> bool:
        """Check if this owner owns the given trip."""
        if self.user:
            return trip.user_id == self.user.id
        if self.guest_session:
            return trip.guest_session_id == self.guest_session.id
        return False


def get_owner_context(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> OwnerContext:
    """Get the current owner context (user or guest).

    Prefers authenticated user over guest session if both exist.
    Raises 401 if neither is available.
    """
    user = get_current_user_optional(request, db)

    if user:
        return OwnerContext(user=user)

    guest_session = get_guest_session_optional(request, db)

    if guest_session:
        return OwnerContext(guest_session=guest_session)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Please log in or continue as guest.",
    )


def get_owner_context_optional(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> OwnerContext | None:
    """Get the current owner context (user or guest) if available, otherwise None."""
    user = get_current_user_optional(request, db)

    if user:
        return OwnerContext(user=user)

    guest_session = get_guest_session_optional(request, db)

    if guest_session:
        return OwnerContext(guest_session=guest_session)

    return None


# ============================================================================
# Trip Ownership Verification
# ============================================================================


def verify_trip_ownership(
    trip_id: UUID,
    owner: OwnerContext,
    db: Session,
) -> Trip:
    """Verify that the owner has access to the specified trip.

    Raises:
        HTTPException: 404 if trip not found or not owned by owner.
    """
    trip = db.get(Trip, trip_id)

    if trip is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found.",
        )

    if not owner.owns_trip(trip):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found.",
        )

    return trip


def get_trip_for_owner(
    trip_id: UUID,
    owner: Annotated[OwnerContext, Depends(get_owner_context)],
    db: Annotated[Session, Depends(get_db)],
) -> Trip:
    """FastAPI dependency to get a trip with ownership verification."""
    return verify_trip_ownership(trip_id, owner, db)


# ============================================================================
# Type Aliases for Cleaner Injection
# ============================================================================

CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentUserOptional = Annotated[User | None, Depends(get_current_user_optional)]
CurrentGuestSession = Annotated[GuestSession, Depends(get_guest_session)]
CurrentGuestSessionOptional = Annotated[GuestSession | None, Depends(get_guest_session_optional)]
CurrentOwner = Annotated[OwnerContext, Depends(get_owner_context)]
CurrentOwnerOptional = Annotated[OwnerContext | None, Depends(get_owner_context_optional)]
