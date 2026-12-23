"""Guest session ORM model for unauthenticated trip planning."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDPrimaryKeyMixin, utcnow


class GuestSession(Base, UUIDPrimaryKeyMixin):
    """Guest session for users who want to try TripWise without registering.

    Guest sessions allow full access to trip planning features while maintaining
    data isolation between guests. Sessions expire after a configurable period
    and can be migrated to registered accounts.
    """

    __tablename__ = "guest_sessions"
    __table_args__ = (
        Index("ix_guest_sessions_token_hash", "token_hash"),
        Index("ix_guest_sessions_expires_at", "expires_at"),
    )

    token_hash: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    last_active_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    # Relationship to trips
    trips: Mapped[list["Trip"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        back_populates="guest_session", cascade="all, delete-orphan"
    )
