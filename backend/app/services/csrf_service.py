"""CSRF protection service using itsdangerous for signed tokens."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from itsdangerous.exc import BadTimeSignature

from app.core.config import get_settings

settings = get_settings()

# Create a serializer for CSRF tokens
_serializer = URLSafeTimedSerializer(
    secret_key=settings.jwt_secret_key,
    salt="csrf-protection",
    signer_kwargs={"digest_method": sha256},
)


def generate_csrf_token(session_id: str | None = None) -> tuple[str, datetime]:
    """Generate a CSRF token.

    Args:
        session_id: Optional session identifier to bind token to session.
                   If None, generates a standalone token.

    Returns:
        Tuple of (csrf_token, expires_at)
    """
    # Create payload with optional session binding
    payload = {"sid": session_id} if session_id else {"type": "csrf"}

    expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.csrf_token_expire_hours)

    # Serialize and sign the payload
    token = _serializer.dumps(payload)

    return token, expires_at


def validate_csrf_token(token: str, session_id: str | None = None) -> bool:
    """Validate a CSRF token.

    Args:
        token: The CSRF token to validate.
        session_id: Optional session ID to verify token binding.

    Returns:
        True if valid, False otherwise.
    """
    max_age = settings.csrf_token_expire_hours * 3600

    try:
        payload = _serializer.loads(token, max_age=max_age)

        # If session_id provided, verify binding
        if session_id is not None:
            return payload.get("sid") == session_id

        return True

    except (BadSignature, SignatureExpired, BadTimeSignature):
        return False
    except Exception:
        return False


def get_csrf_token_max_age() -> int:
    """Get the max age for CSRF tokens in seconds."""
    return settings.csrf_token_expire_hours * 3600
