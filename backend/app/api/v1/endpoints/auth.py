"""Authentication endpoints for registration, login, logout, and token refresh."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import (
    CurrentUser,
    CurrentUserOptional,
    CurrentGuestSessionOptional,
    get_owner_context_optional,
)
from app.db.session import get_db
from app.models.user import RefreshToken, User
from app.schemas.auth import (
    AuthStatusResponse,
    CsrfTokenResponse,
    GuestMigrationRequest,
    GuestMigrationResponse,
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    RegisterRequest,
    RegisterResponse,
    TokenRefreshResponse,
    UserPublic,
)
from app.services.auth_service import (
    authenticate_user,
    clear_auth_cookies,
    clear_guest_cookie,
    create_access_token,
    create_user_session,
    decode_access_token,
    get_token_from_cookie,
    migrate_guest_trips_to_user,
    register_user,
    revoke_refresh_token,
    revoke_all_user_tokens,
    set_auth_cookies,
    validate_refresh_token,
)
from app.services.csrf_service import generate_csrf_token, validate_csrf_token

router = APIRouter(prefix="/auth", tags=["authentication"])
settings = get_settings()


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(
    request: Request,
    payload: RegisterRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    guest_session: CurrentGuestSessionOptional = None,
) -> RegisterResponse:
    """Register a new user account.

    If a valid guest session exists, the guest's trips will be migrated
    to the new account automatically.
    """
    user = register_user(
        db=db,
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
    )

    # Create session tokens
    access_token = create_access_token(user.id, user.email, user.role)
    refresh_token_raw, _ = create_user_session(db, user)

    # Migrate guest trips if applicable
    trips_migrated = 0
    if guest_session:
        trips_migrated, _ = migrate_guest_trips_to_user(db, guest_session, user)
        clear_guest_cookie(response)

    # Set cookies
    set_auth_cookies(response, access_token, refresh_token_raw)

    return RegisterResponse(
        user=UserPublic.model_validate(user),
        message=f"Registration successful. {trips_migrated} guest trips migrated." if trips_migrated else "Registration successful",
    )


@router.post("/login", response_model=LoginResponse)
def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    guest_session: CurrentGuestSessionOptional = None,
) -> LoginResponse:
    """Authenticate a user and create a session.

    If a valid guest session exists with trips, the user will be offered
    the option to import those trips (not automatic on login).
    """
    user = authenticate_user(
        db=db,
        email=payload.email,
        password=payload.password,
    )

    # Create session tokens
    access_token = create_access_token(user.id, user.email, user.role)
    refresh_token_raw, _ = create_user_session(db, user)

    # Set cookies
    set_auth_cookies(response, access_token, refresh_token_raw)

    # Note: Guest trips are NOT automatically migrated on login
    # User must explicitly call /guest/claim endpoint

    return LoginResponse(
        user=UserPublic.model_validate(user),
        message="Login successful",
    )


@router.post("/logout", response_model=LogoutResponse)
def logout(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> LogoutResponse:
    """Log out the current user by revoking their session."""
    refresh_token = get_token_from_cookie(request, "refresh_token")

    if refresh_token:
        revoke_refresh_token(db, refresh_token)

    clear_auth_cookies(response)

    return LogoutResponse(message="Logged out successfully")


@router.post("/refresh", response_model=TokenRefreshResponse)
def refresh_token(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> TokenRefreshResponse:
    """Refresh the access token using a valid refresh token.

    Implements refresh token rotation for enhanced security.
    """
    refresh_token_raw = get_token_from_cookie(request, "refresh_token")

    if not refresh_token_raw:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No refresh token provided.",
        )

    # Validate the refresh token
    refresh_token_obj = validate_refresh_token(db, refresh_token_raw)

    if not refresh_token_obj:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    # Get the user
    user = db.get(User, refresh_token_obj.user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )

    # Revoke the old refresh token (rotation)
    from datetime import datetime, timezone
    refresh_token_obj.revoked_at = datetime.now(timezone.utc)

    # Create new tokens
    access_token = create_access_token(user.id, user.email, user.role)
    new_refresh_token_raw, _ = create_user_session(db, user)

    db.commit()

    # Set new cookies
    set_auth_cookies(response, access_token, new_refresh_token_raw)

    return TokenRefreshResponse(message="Token refreshed successfully")


@router.get("/me", response_model=AuthStatusResponse)
def get_current_auth_status(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: CurrentUserOptional = None,
    guest_session: CurrentGuestSessionOptional = None,
) -> AuthStatusResponse:
    """Get the current authentication status.

    Returns information about the current user or guest session.
    """
    if user:
        return AuthStatusResponse(
            authenticated=True,
            user=UserPublic.model_validate(user),
            is_guest=False,
            guest_id=None,
        )

    if guest_session:
        return AuthStatusResponse(
            authenticated=False,
            user=None,
            is_guest=True,
            guest_id=guest_session.id,
        )

    return AuthStatusResponse(
        authenticated=False,
        user=None,
        is_guest=False,
        guest_id=None,
    )


@router.get("/csrf", response_model=CsrfTokenResponse)
def get_csrf_token(
    request: Request,
    user: CurrentUserOptional = None,
) -> CsrfTokenResponse:
    """Get a CSRF token for state-changing requests.

    The token should be included in the X-CSRF-Token header for
    POST, PUT, PATCH, and DELETE requests.
    """
    from datetime import datetime, timedelta, timezone

    session_id = str(user.id) if user else None
    token, expires_at = generate_csrf_token(session_id)

    return CsrfTokenResponse(
        csrf_token=token,
        expires_at=expires_at,
    )


@router.post("/migrate-guest", response_model=GuestMigrationResponse)
def migrate_guest_trips(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    user: CurrentUser,
    guest_session: CurrentGuestSessionOptional = None,
) -> GuestMigrationResponse:
    """Migrate guest trips to the authenticated user account.

    This endpoint allows users who logged in (not registered) to
    import their guest trips to their existing account.
    """
    if not guest_session:
        return GuestMigrationResponse(
            message="No guest session to migrate.",
            trips_migrated=0,
            trips_preserved=[],
        )

    # Migrate trips
    trips_migrated, trip_ids = migrate_guest_trips_to_user(db, guest_session, user)

    # Clear guest cookie
    clear_guest_cookie(response)

    return GuestMigrationResponse(
        message=f"Successfully migrated {trips_migrated} trip(s) to your account.",
        trips_migrated=trips_migrated,
        trips_preserved=trip_ids,
    )
