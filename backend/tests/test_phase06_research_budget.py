"""Phase 06 automated tests: Mumbai 7-day 3-traveler ₹20,000 total budget,
hostel math, price_unit extraction, contingency enforcement, and infeasible budgets.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from app.services import llm_agent_planner
from app.services.llm_service import LLMResponse
from app.services.research_service import (
    ResearchBundle,
    ResearchResultItem,
    _extract_price,
)
from app.services.trip_context import TripContext


class _MockResearch:
    name = "tavily"

    def __init__(self, bundle: ResearchBundle) -> None:
        self._bundle = bundle

    def search_destination(self, destination: str, **kwargs: Any) -> ResearchBundle:
        return self._bundle


def test_price_unit_extraction_honesty() -> None:
    p1, v1, s1, u1 = _extract_price("Dorm bed starts at ₹450 per bed in Colaba")
    assert (p1, v1, s1, u1) == ("₹450", 450.0, "researched", "per_bed")

    p2, v2, s2, u2 = _extract_price("Private room ₹2,400 per room near station")
    assert (p2, v2, s2, u2) == ("₹2,400", 2400.0, "researched", "per_room")

    p3, v3, s3, u3 = _extract_price("Great scenic waterfront promenade with free entry")
    assert (p3, v3, s3, u3) == (None, None, "unknown", "unknown")


def test_mumbai_7_day_3_traveler_20000_total_budget_hostel_math(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify 7 days (6 nights), 3 travelers, ₹20,000 TOTAL cap with hostel dorm math."""
    bundle = ResearchBundle(
        provider="tavily",
        status="completed",
        destination="Mumbai",
        retrieved_at="2026-12-22T17:30:00+00:00",
        results=[
            ResearchResultItem(
                category="accommodation",
                name="Colaba Youth Hostel Dorm",
                location="Mumbai",
                description="Budget dorm beds near Gateway of India.",
                price_text="₹450",
                extracted_price_inr=450.0,
                price_status="researched",
                price_unit="per_bed",
                source_url="https://example.org/mumbai/hostel-dorm",
                retrieved_at="2026-12-22T17:30:00+00:00",
            ),
            ResearchResultItem(
                category="attraction",
                name="Gateway of India & Marine Drive",
                location="Mumbai",
                description="Free public landmarks in South Mumbai.",
                price_text=None,
                extracted_price_inr=None,
                price_status="unknown",
                price_unit="unknown",
                source_url="https://example.org/mumbai/waterfront",
                retrieved_at="2026-12-22T17:30:00+00:00",
            ),
        ],
    )

    def _payload(name: str) -> dict[str, Any]:
        return {
            "SupervisorOut": {"strategy_summary": "Ultra-budget 7-day Mumbai", "focus_areas": ["Colaba", "Bandra"]},
            "RequirementOut": {
                "normalized_destination": "Mumbai",
                "num_days": 7,
                "nights": 6,
                "rooms_needed": 2,
                "daily_target_hint_inr": 2700,
                "key_constraints": ["Hard INR 20,000 total for 3 travelers"],
            },
            "DestinationResearchOut": {
                "overview": "Budget coastal metropolis with affordable local trains.",
                "recommended_neighborhoods": ["Colaba", "Dadar", "Andheri"],
                "best_time_notes": "Winter season.",
                "practical_tips": ["Use Mumbai Local Train."],
            },
            "TransportationOut": {
                "summary": "Local train pass",
                "items": [
                    {
                        "title": "7-Day Mumbai Suburban Rail Pass",
                        "description": "Budget local rail travel",
                        "location_name": "CSMT",
                        "estimated_unit_cost_inr": 350,
                        "duration_minutes": 30,
                    }
                ],
            },
            "AccommodationOut": {
                "summary": "Hostel dorms vs budget hotel",
                "selected": {
                    "title": "Budget Inn Private Room",
                    "description": "Two private rooms for 6 nights",
                    "neighborhood": "Andheri",
                    "stay_type": "budget_hotel",
                    "pricing_unit": "per_room_per_night",
                    "estimated_nightly_cost_inr": 1500,  # 1500 * 6 * 2 = 18000 (over!)
                    "cost_tier": "budget",
                },
                "budget_alternative": {
                    "title": "Colaba Youth Hostel Dorm",
                    "description": "Dorm beds for 3 travelers",
                    "neighborhood": "Colaba",
                    "stay_type": "dormitory",
                    "pricing_unit": "per_bed_per_night",
                    "estimated_nightly_cost_inr": 450,  # 450 * 6 * 3 = 8100!
                    "cost_tier": "economy",
                    "source_url": "https://example.org/mumbai/hostel-dorm",
                },
            },
            "FoodOut": {
                "summary": "Budget local street meals",
                "meals": [
                    {
                        "day_number": d,
                        "meal_type": "lunch",
                        "title": f"Local Veg Thali Day {d}",
                        "description": "Affordable eatery meal",
                        "location_name": "Fort, Mumbai",
                        "start_time_hhmm": "13:00",
                        "estimated_cost_per_person_inr": 180,
                    }
                    for d in range(1, 8)
                ],
            },
            "ActivityOut": {
                "summary": "Free Mumbai highlights",
                "day_themes": [{"day_number": d, "theme_title": f"Mumbai Day {d}"} for d in range(1, 8)],
                "activities": [
                    {
                        "day_number": d,
                        "title": f"Mumbai Public Landmark Walk {d}",
                        "description": "Free sightseeing in Mumbai",
                        "location_name": "South Mumbai",
                        "start_time_hhmm": "09:30",
                        "duration_minutes": 90,
                        "estimated_cost_per_person_inr": 0,
                        "source_url": "https://example.org/mumbai/waterfront",
                    }
                    for d in range(1, 8)
                ],
            },
            "BudgetCommentaryOut": {
                "feasibility_note": "Hostel dorm brings 7-day group trip inside INR 20,000.",
                "biggest_cost_driver": "accommodation",
                "saving_suggestions": ["Use dorm beds and free public landmarks."],
            },
            "OptimizerOut": {"rationale": "Dorm swap fits budget.", "adjustments": []},
        }[name]

    def fake_gen(sys_p, user_p, schema_cls, **kwargs):
        data = _payload(schema_cls.__name__)
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=35,
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    result = llm_agent_planner.generate_real_llm_plan(
        origin_city="Pune",
        destination_name="Mumbai",
        start_date=date(2027, 2, 1),
        end_date=date(2027, 2, 7),
        traveler_count=3,
        target_budget=Decimal(20000),
        budget_scope="total",
        research_provider=_MockResearch(bundle),
    )

    # Exact canonical context check
    assert result.trip_context is not None
    assert result.trip_context.duration_days == 7
    assert result.trip_context.nights == 6
    assert result.trip_context.total_budget == Decimal("20000.00")
    assert result.trip_context.available_planned_spend == Decimal("19047.62")

    # Initial: stay 1500*6*2=18000 + transport 350*3=1050 + food 180*7*3=3780 = 22830 (OVER!)
    # After dorm swap: stay 450*6*3=8100 + 1050 + 3780 = 12930 + 5% (646.50) = 13576.50 (WITHIN!)
    assert result.optimization_iterations == 1
    assert result.budget.accommodation_total == Decimal("8100.00")
    assert result.budget.transport_total == Decimal("1050.00")
    assert result.budget.food_total == Decimal("3780.00")
    assert result.budget.subtotal == Decimal("12930.00")
    assert result.budget.contingency_total == Decimal("646.50")
    assert result.budget.grand_total == Decimal("13576.50")
    assert result.budget.per_person_total == Decimal("4525.50")
    assert result.budget.grand_total <= Decimal("20000.00")
    assert result.budget.status == "within_budget"

    # Every day present & Mumbai-valid
    assert len(result.days) == 7
    assert result.validation_report is not None
    assert result.validation_report["is_valid"] is True

    # Verify TripContext total vs per-person helper
    pp_ctx = TripContext.build(
        origin="Pune",
        destination="Mumbai",
        start_date=date(2027, 2, 1),
        end_date=date(2027, 2, 7),
        traveler_count=3,
        budget_amount=Decimal(20000),
        budget_scope="per_person",
    )
    assert pp_ctx.total_budget == Decimal("60000.00")
