"""Canonical TripContext shared by every TripWise AI agent and persisted to PostgreSQL.

Eliminates budget-scope confusion (total vs per-person), duration drift,
traveller-count errors, and destination mismatch across specialist agents.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.services.budget_engine import compute_available_planned_spend, normalize_total_budget, q2


class TripContext(BaseModel):
    """Immutable canonical constraints passed identically to every agent."""

    destination: str
    origin: str
    start_date: date
    end_date: date
    duration_days: int = Field(ge=1)
    nights: int = Field(ge=1)
    traveler_count: int = Field(ge=1)
    rooms_needed: int = Field(ge=1)

    # Budget authority (strictly INR / configured currency, Decimal)
    entered_budget: Decimal = Field(gt=0)
    budget_scope: Literal["total", "per_person"] = "total"
    total_budget: Decimal = Field(gt=0)
    per_person_budget: Decimal = Field(gt=0)
    contingency_percent: Decimal = Field(default=Decimal(5), ge=0, le=25)
    available_planned_spend: Decimal = Field(gt=0)
    currency: str = "INR"

    # Style & constraints
    travel_style: str = "balanced"
    dietary_restrictions: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    accommodation_preferences: list[str] = Field(default_factory=list)
    transportation_preferences: list[str] = Field(default_factory=list)
    accessibility_requirements: list[str] = Field(default_factory=list)
    user_instructions: str = ""

    # Deterministic per-category budget guide (sums to available_planned_spend)
    category_guide: dict[str, Decimal] = Field(default_factory=dict)

    @classmethod
    def build(
        cls,
        *,
        origin: str,
        destination: str,
        start_date: date,
        end_date: date,
        traveler_count: int,
        budget_amount: Decimal,
        budget_scope: Literal["total", "per_person"] = "total",
        currency: str = "INR",
        contingency_percent: Decimal = Decimal(5),
        travel_style: str = "balanced",
        dietary_restrictions: list[str] | None = None,
        interests: list[str] | None = None,
        accommodation_preferences: list[str] | None = None,
        transportation_preferences: list[str] | None = None,
        accessibility_requirements: list[str] | None = None,
        user_instructions: str = "",
    ) -> TripContext:
        duration_days = max(1, (end_date - start_date).days + 1)
        nights = max(1, duration_days - 1) if duration_days > 1 else 1
        rooms_needed = max(1, (traveler_count + 1) // 2)

        total_budget = normalize_total_budget(budget_amount, budget_scope, traveler_count)
        per_person_budget = q2(total_budget / Decimal(traveler_count))
        available = compute_available_planned_spend(total_budget, contingency_percent)

        # Deterministic spending envelope (hostel/budget-first when per-person/day is tight)
        acc_cap = q2(available * Decimal("0.34"))
        trn_cap = q2(available * Decimal("0.26"))
        food_cap = q2(available * Decimal("0.22"))
        act_cap = q2(available - acc_cap - trn_cap - food_cap)

        return cls(
            destination=destination.strip(),
            origin=origin.strip(),
            start_date=start_date,
            end_date=end_date,
            duration_days=duration_days,
            nights=nights,
            traveler_count=traveler_count,
            rooms_needed=rooms_needed,
            entered_budget=q2(budget_amount),
            budget_scope=budget_scope,
            total_budget=total_budget,
            per_person_budget=per_person_budget,
            contingency_percent=q2(contingency_percent),
            available_planned_spend=available,
            currency=currency.strip().upper(),
            travel_style=travel_style,
            dietary_restrictions=list(dietary_restrictions or []),
            interests=list(interests or []),
            accommodation_preferences=list(accommodation_preferences or []),
            transportation_preferences=list(transportation_preferences or []),
            accessibility_requirements=list(accessibility_requirements or []),
            user_instructions=user_instructions.strip(),
            category_guide={
                "accommodation": acc_cap,
                "transport": trn_cap,
                "food": food_cap,
                "activity": act_cap,
            },
        )

    @property
    def is_budget_tight(self) -> bool:
        """True when per-person, per-day planned spend suggests hostel/budget-first mode."""
        per_person_per_day = self.available_planned_spend / Decimal(
            max(1, self.traveler_count * self.duration_days)
        )
        return per_person_per_day <= Decimal(3500)

    def to_prompt_block(self) -> str:
        diet = ", ".join(self.dietary_restrictions) or "No special restriction"
        interests = ", ".join(self.interests) or "General destination highlights"
        acc_pref = ", ".join(self.accommodation_preferences) or (
            "Hostels / dormitories / budget guesthouses (budget-first)"
            if self.is_budget_tight
            else "Affordable well-rated stays"
        )
        trn_pref = ", ".join(self.transportation_preferences) or "Cost-effective public/shared transport"
        access = ", ".join(self.accessibility_requirements) or "None specified"
        notes = self.user_instructions or "None"
        return (
            f"=== CANONICAL TRIP CONTEXT (STRICT CONSTRAINTS) ===\n"
            f"Destination: {self.destination} (ONLY recommend places inside {self.destination}!)\n"
            f"Origin: {self.origin}\n"
            f"Dates: {self.start_date.isoformat()} to {self.end_date.isoformat()} "
            f"({self.duration_days} day(s), {self.nights} night(s))\n"
            f"Travelers: {self.traveler_count} traveler(s) ({self.rooms_needed} room(s) OR {self.traveler_count} dorm bed(s))\n"
            f"Budget Entered: {self.currency} {self.entered_budget} ({self.budget_scope})\n"
            f"HARD TOTAL GROUP BUDGET CAP (ALL {self.traveler_count} travelers, ALL {self.duration_days} days, INCL. {self.contingency_percent}% contingency): "
            f"{self.currency} {self.total_budget}\n"
            f"Per-person share of total cap: {self.currency} {self.per_person_budget}\n"
            f"MAX AVAILABLE PLANNED SPEND (before {self.contingency_percent}% contingency): "
            f"{self.currency} {self.available_planned_spend}\n"
            f"Suggested category caps for ENTIRE GROUP: "
            f"Accommodation <= {self.category_guide['accommodation']}, "
            f"Transport <= {self.category_guide['transport']}, "
            f"Food <= {self.category_guide['food']}, "
            f"Activities <= {self.category_guide['activity']}\n"
            f"Travel Style / Pace: {self.travel_style}\n"
            f"Dietary Restrictions: {diet}\n"
            f"Interests: {interests}\n"
            f"Accommodation Preference: {acc_pref}\n"
            f"Transport Preference: {trn_pref}\n"
            f"Accessibility: {access}\n"
            f"Special Instructions: {notes}\n"
            f"IMPORTANT: Do NOT treat {self.currency} {self.total_budget} as per-person! "
            f"Do NOT invent URLs, ratings, or live room availability."
        )

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "destination": self.destination,
            "origin": self.origin,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "duration_days": self.duration_days,
            "nights": self.nights,
            "traveler_count": self.traveler_count,
            "rooms_needed": self.rooms_needed,
            "entered_budget": str(self.entered_budget),
            "budget_scope": self.budget_scope,
            "total_budget": str(self.total_budget),
            "per_person_budget": str(self.per_person_budget),
            "contingency_percent": str(self.contingency_percent),
            "available_planned_spend": str(self.available_planned_spend),
            "currency": self.currency,
            "travel_style": self.travel_style,
            "dietary_restrictions": self.dietary_restrictions,
            "interests": self.interests,
            "accommodation_preferences": self.accommodation_preferences,
            "transportation_preferences": self.transportation_preferences,
            "accessibility_requirements": self.accessibility_requirements,
            "user_instructions": self.user_instructions,
            "is_budget_tight": self.is_budget_tight,
            "category_guide": {k: str(v) for k, v in self.category_guide.items()},
        }
