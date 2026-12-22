"""Pydantic v2 request and response schemas for the TripWise AI MVP."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class DestinationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID | None = None
    slug: str
    name: str
    state_or_region: str
    country: str
    summary: str
    best_season: str | None = None
    avg_daily_budget_min: Decimal | None = None
    avg_daily_budget_max: Decimal | None = None
    currency: str = "INR"
    image_url: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class CreateTripRequest(BaseModel):
    title: str | None = Field(default=None, max_length=160)
    origin_city: str = Field(min_length=2, max_length=120)
    destination_name: str = Field(min_length=2, max_length=120)
    start_date: date
    end_date: date
    traveler_count: int = Field(default=1, ge=1, le=20)
    total_budget: Decimal = Field(gt=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    pace: Literal["relaxed", "balanced", "packed"] = "balanced"
    dietary_preferences: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_dates(self) -> "CreateTripRequest":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        self.currency = self.currency.strip().upper()
        return self


class BudgetEstimateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    trip_id: UUID
    currency: str
    target_budget: Decimal
    transport_total: Decimal
    accommodation_total: Decimal
    food_total: Decimal
    activities_total: Decimal
    contingency_total: Decimal
    grand_total: Decimal
    variance: Decimal
    per_person_total: Decimal
    status: str
    version: int
    calculated_at: datetime


class ItineraryItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    day_id: UUID
    sort_order: int
    category: str
    title: str
    description: str | None
    start_time: time | None
    duration_minutes: int | None
    location_name: str | None
    latitude: float | None
    longitude: float | None
    unit_cost: Decimal
    quantity: int
    total_cost: Decimal
    cost_tier: str | None
    provenance: str
    source_url: str | None = None
    is_locked: bool
    allocation_scope: Literal["daily", "trip"] = "daily"
    is_selected: bool = True
    check_in_date: date | None = None
    check_out_date: date | None = None
    stay_nights: int | None = None


class ItineraryDayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    day_number: int
    calendar_date: date | None
    theme_title: str | None
    notes: str | None
    items: list[ItineraryItemOut] = Field(default_factory=list)


class AgentExecutionRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    event_seq: int
    agent_name: str
    attempt_number: int
    status: str
    duration_ms: int | None
    input_summary: dict[str, Any] | None
    output_summary: dict[str, Any] | None
    error_detail: str | None
    created_at: datetime


class AgentRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    trip_id: UUID
    status: str
    optimization_iterations: int
    swap_history: list[dict[str, Any]]
    warnings: list[str]
    error_message: str | None
    started_at: datetime
    completed_at: datetime | None
    records: list[AgentExecutionRecordOut] = Field(default_factory=list)


class TripSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    origin_city: str
    destination_name: str
    start_date: date
    end_date: date
    traveler_count: int
    total_budget: Decimal
    currency: str
    pace: str
    dietary_preferences: list[str]
    interests: list[str]
    status: str
    created_at: datetime
    updated_at: datetime
    image_url: str | None = None
    latest_budget: BudgetEstimateOut | None = None


class TripDetailOut(TripSummaryOut):
    days: list[ItineraryDayOut] = Field(default_factory=list)
    latest_agent_run: AgentRunOut | None = None


class RecalculateBudgetRequest(BaseModel):
    target_budget: Decimal | None = Field(default=None, gt=0)
    contingency_percent: Decimal = Field(default=Decimal(5), ge=0, le=25)


class UpdateItemRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    unit_cost: Decimal | None = Field(default=None, ge=0)
    quantity: int | None = Field(default=None, ge=1, le=50)
    is_locked: bool | None = None
    is_selected: bool | None = None


class BudgetBreakdownResponse(BaseModel):
    trip_id: UUID
    traveler_count: int
    latest: BudgetEstimateOut
    daily_total: str
    trip_level_total: str
    by_day: list[dict[str, Any]]
    by_category: list[dict[str, Any]]
    swap_history: list[dict[str, Any]]
    warnings: list[str]
