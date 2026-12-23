"""Guest session endpoints for unauthenticated trip planning."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.deps import CurrentGuestSession, CurrentGuestSessionOptional, CurrentUserOptional
from app.db.session import get_db
from app.schemas.auth import GuestSessionResponse
from app.services.auth_service import (
    clear_guest_cookie,
    create_guest_session,
    set_guest_cookie,
    validate_guest_session,
    get_token_from_cookie,
)

router = APIRouter(prefix="/guest", tags=["guest"])


@router.post(
    "/session",
    response_model=GuestSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_guest_session_endpoint(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    existing_guest: CurrentGuestSessionOptional = None,
    user: CurrentUserOptional = None,
) -> GuestSessionResponse:
    """Create a new guest session.

    If the user is already authenticated, returns an error.
    If a valid guest session already exists, returns that session.
    """
    # Don't create guest session for authenticated users
    if user:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot create guest session while logged in.",
        )

    # Return existing session if valid
    if existing_guest:
        return GuestSessionResponse.model_validate(existing_guest)

    # Create new guest session
    guest_session, raw_token = create_guest_session(db)

    # Set guest cookie
    set_guest_cookie(response, raw_token)

    return GuestSessionResponse.model_validate(guest_session)


@router.get("/session", response_model=GuestSessionResponse)
def get_guest_session_endpoint(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    guest_session: CurrentGuestSessionOptional = None,
) -> GuestSessionResponse:
    """Get the current guest session status.

    Returns the guest session if valid, or 401 if expired/invalid.
    """
    if not guest_session:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No valid guest session found.",
        )

    return GuestSessionResponse.model_validate(guest_session)


@router.post("/session/refresh", response_model=GuestSessionResponse)
def refresh_guest_session(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    guest_session: CurrentGuestSession,
) -> GuestSessionResponse:
    """Refresh a guest session to extend its validity.

    Creates a new token and extends the expiration date.
    """
    from datetime import datetime, timedelta, timezone
    from app.core.config import get_settings

    settings = get_settings()

    # Extend expiration
    now = datetime.now(timezone.utc)
    guest_session.expires_at = now + timedelta(days=settings.guest_session_expire_days)
    guest_session.last_active_at = now

    # Generate new token
    from app.services.auth_service import create_guest_session_token, hash_token
    raw_token, token_hash = create_guest_session_token()

    # Update session with new token hash
    guest_session.token_hash = token_hash

    db.commit()
    db.refresh(guest_session)

    # Set new cookie
    set_guest_cookie(response, raw_token)

    return GuestSessionResponse.model_validate(guest_session)


@router.delete("/session", status_code=status.HTTP_204_NO_CONTENT)
def delete_guest_session(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    guest_session: CurrentGuestSessionOptional = None,
) -> None:
    """Delete the current guest session.

    This will remove the guest cookie and invalidate the session.
    Note: This does NOT delete trips associated with the guest session.
    """
    if guest_session:
        # Invalidate the session by setting expired
        from datetime import datetime, timezone
        guest_session.expires_at = datetime.now(timezone.utc)
        db.commit()

    clear_guest_cookie(response)


@router.post("/claim", response_model=dict)
def claim_guest_trips(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    user: CurrentUserOptional = None,
    guest_session: CurrentGuestSessionOptional = None,
) -> dict:
    """Claim guest trips for an authenticated or new account.

    This endpoint is called after registration to migrate guest trips.
    If user is authenticated, migrates to their account.
    If not authenticated, returns info about claimable trips.
    """
    from app.models.trip import Trip
    from sqlalchemy import select

    if not guest_session:
        return {
            "message": "No guest session found.",
            "trips_available": 0,
            "trip_ids": [],
        }

    # Count guest trips
    trips = db.execute(
        select(Trip).where(Trip.guest_session_id == guest_session.id)
    ).scalars().all()

    trip_count = len(trips)

    if user:
        # Migrate trips to user
        from app.services.auth_service import migrate_guest_trips_to_user
        trips_migrated, trip_ids = migrate_guest_trips_to_user(db, guest_session, user)
        clear_guest_cookie(response)

        return {
            "message": f"Successfully claimed {trips_migrated} trip(s).",
            "trips_available": 0,
            "trips_migrated": trips_migrated,
            "trip_ids": [str(tid) for tid in trip_ids],
        }

    return {
        "message": f"You have {trip_count} trip(s) that can be claimed by creating an account.",
        "trips_available": trip_count,
        "trip_ids": [str(t.id) for t in trips],
    }
