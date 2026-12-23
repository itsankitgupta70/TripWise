"""Administrator-only account management endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require_admin
from app.db.session import get_db
from app.models.user import User
from app.services.csrf_service import validate_csrf_token

router = APIRouter(prefix="/admin", tags=["administration"])


class UserEmailRequest(BaseModel):
    email: EmailStr


def _validate_admin_csrf(request: Request, admin: User) -> None:
    csrf_token = request.headers.get("X-CSRF-Token")
    if not csrf_token or not validate_csrf_token(csrf_token, str(admin.id)):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A valid session CSRF token is required.",
        )


def _find_user(db: Session, email: EmailStr) -> User:
    target = db.execute(
        select(User).where(User.email == str(email).lower())
    ).scalar_one_or_none()
    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account exists for that email address.",
        )
    return target


@router.post("/users/promote")
def promote_user(
    payload: UserEmailRequest,
    request: Request,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    """Grant an existing active user administrator access."""
    _validate_admin_csrf(request, admin)
    target = _find_user(db, payload.email)
    if not target.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An inactive account cannot be promoted.",
        )

    if target.role != "admin":
        target.role = "admin"
        db.commit()
        message = "User promoted to administrator."
    else:
        message = "User is already an administrator."

    return {"email": target.email, "role": target.role, "message": message}


@router.post("/users/demote")
def demote_user(
    payload: UserEmailRequest,
    request: Request,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    """Remove administrator access without demoting the last active administrator."""
    _validate_admin_csrf(request, admin)

    active_admin_ids = db.execute(
        select(User.id)
        .where(User.role == "admin", User.is_active.is_(True))
        .order_by(User.id)
        .with_for_update()
    ).scalars().all()
    target = _find_user(db, payload.email)

    if target.role != "admin":
        return {
            "email": target.email,
            "role": target.role,
            "message": "User is not an administrator.",
        }
    if target.is_active and len(active_admin_ids) <= 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The last active administrator cannot be demoted.",
        )

    target.role = "user"
    db.commit()
    return {
        "email": target.email,
        "role": target.role,
        "message": "User demoted to standard user.",
    }
