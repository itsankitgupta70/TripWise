"""Destination, Trip, Traveler, ItineraryDay, and ItineraryItem ORM models."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Double,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, JSONBType, TimestampMixin, UUIDPrimaryKeyMixin, utcnow


class Destination(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "destinations"
    __table_args__ = (Index("ix_destinations_featured_country", "is_featured", "country"),)

    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    state_or_region: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    latitude: Mapped[float | None] = mapped_column(Double, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Double, nullable=True)
    best_season: Mapped[str | None] = mapped_column(String(120), nullable=True)
    avg_daily_budget_min: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    avg_daily_budget_max: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_attribution: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    trips: Mapped[list["Trip"]] = relationship(back_populates="destination")
    research_documents: Mapped[list["ResearchDocument"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        back_populates="destination"
    )


class Trip(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """MVP models ONE primary destination per trip (extensible via future trip_destinations).

    Supports both registered user ownership and guest session ownership.
    Every trip must have exactly one owner - either a user or a guest session.
    """

    __tablename__ = "trips"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="ck_trips_date_range"),
        CheckConstraint("traveler_count >= 1", name="ck_trips_traveler_count"),
        CheckConstraint("total_budget > 0", name="ck_trips_total_budget_positive"),
        CheckConstraint(
            "status IN ('draft', 'planning', 'planned', 'archived')",
            name="ck_trips_status",
        ),
        CheckConstraint(
            "pace IN ('relaxed', 'balanced', 'packed')",
            name="ck_trips_pace",
        ),
        # Ownership constraint: must have exactly one owner (user OR guest_session)
        CheckConstraint(
            "(user_id IS NOT NULL AND guest_session_id IS NULL) OR "
            "(user_id IS NULL AND guest_session_id IS NOT NULL)",
            name="ck_trips_exclusive_owner",
        ),
        Index("ix_trips_user_status_updated", "user_id", "status", "updated_at"),
        Index("ix_trips_guest_session_id", "guest_session_id"),
    )

    user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    guest_session_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("guest_sessions.id", ondelete="CASCADE"), nullable=True
    )
    destination_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("destinations.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    origin_city: Mapped[str] = mapped_column(String(120), nullable=False)
    destination_name: Mapped[str] = mapped_column(String(120), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    traveler_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    total_budget: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    pace: Mapped[str] = mapped_column(String(20), default="balanced", nullable=False)
    dietary_preferences: Mapped[list[str]] = mapped_column(
        JSONBType, default=list, nullable=False
    )
    interests: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)

    user: Mapped["User | None"] = relationship(back_populates="trips")  # type: ignore[name-defined]  # noqa: F821
    guest_session: Mapped["GuestSession | None"] = relationship(  # type: ignore[name-defined]  # noqa: F821
        back_populates="trips"
    )
    destination: Mapped[Destination | None] = relationship(back_populates="trips")
    travelers: Mapped[list["Traveler"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan"
    )
    days: Mapped[list["ItineraryDay"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan"
    )
    budget_estimates: Mapped[list["BudgetEstimate"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        back_populates="trip", cascade="all, delete-orphan"
    )
    agent_runs: Mapped[list["AgentRun"]] = relationship(  # type: ignore[name-defined]  # noqa: F821
        back_populates="trip", cascade="all, delete-orphan"
    )


class Traveler(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "travelers"
    __table_args__ = (
        CheckConstraint(
            "age_group IN ('adult', 'child', 'senior', 'infant')",
            name="ck_travelers_age_group",
        ),
    )

    trip_id: Mapped[UUID] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), index=True, nullable=False
    )
    label: Mapped[str] = mapped_column(String(80), nullable=False)
    age_group: Mapped[str] = mapped_column(String(20), default="adult", nullable=False)
    dietary_notes: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    trip: Mapped[Trip] = relationship(back_populates="travelers")


class ItineraryDay(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "itinerary_days"
    __table_args__ = (
        UniqueConstraint("trip_id", "day_number", name="uq_itinerary_days_trip_day"),
        CheckConstraint("day_number >= 1", name="ck_itinerary_days_positive"),
    )

    trip_id: Mapped[UUID] = mapped_column(
        ForeignKey("trips.id", ondelete="CASCADE"), nullable=False
    )
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    calendar_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    theme_title: Mapped[str | None] = mapped_column(String(160), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    trip: Mapped[Trip] = relationship(back_populates="days")
    items: Mapped[list["ItineraryItem"]] = relationship(
        back_populates="day", cascade="all, delete-orphan"
    )


class ItineraryItem(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "itinerary_items"
    __table_args__ = (
        CheckConstraint("unit_cost >= 0", name="ck_items_unit_cost_nonneg"),
        CheckConstraint("quantity >= 1", name="ck_items_quantity_positive"),
        CheckConstraint("total_cost >= 0", name="ck_items_total_cost_nonneg"),
        CheckConstraint(
            "category IN ('transport', 'accommodation', 'food', 'activity')",
            name="ck_items_category",
        ),
        CheckConstraint(
            "provenance IN ('web_researched', 'rag_seeded', 'estimated', 'user_added')",
            name="ck_items_provenance",
        ),
        Index("ix_itinerary_items_day_order", "day_id", "sort_order"),
        Index("ix_itinerary_items_category", "category"),
    )

    day_id: Mapped[UUID] = mapped_column(
        ForeignKey("itinerary_days.id", ondelete="CASCADE"), nullable=False
    )
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    category: Mapped[str] = mapped_column(String(24), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    location_name: Mapped[str | None] = mapped_column(String(180), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Double, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Double, nullable=True)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    total_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    cost_tier: Mapped[str | None] = mapped_column(String(20), nullable=True)
    provenance: Mapped[str] = mapped_column(String(24), default="estimated", nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_locked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONBType, default=dict, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    day: Mapped[ItineraryDay] = relationship(back_populates="items")
