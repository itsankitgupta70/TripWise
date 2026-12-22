"""Tests verifying that TripWise AI uses a REAL compiled LangGraph StateGraph."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from app.services import llm_agent_planner
from app.services.llm_agent_planner import (
    GRAPH_NODE_NAMES,
    TRIP_GRAPH,
    build_trip_graph,
)
from app.services.llm_service import LLMResponse
from app.services.research_service import ResearchBundle


class _NoopResearch:
    name = "tavily"

    def search_destination(self, destination: str, **kwargs: Any) -> ResearchBundle:
        return ResearchBundle(
            provider="tavily",
            status="unavailable",
            destination=destination,
            retrieved_at="2026-12-23T00:00:00+00:00",
            results=[],
            warning="Test noop research.",
        )


def _mock_payload(schema_name: str, *, hotel_nightly: float = 2000.0, alt_nightly: float = 800.0) -> dict[str, Any]:
    return {
        "SupervisorOut": {"strategy_summary": "Balanced Jaipur plan", "focus_areas": ["Old City"]},
        "RequirementOut": {
            "normalized_destination": "Jaipur",
            "num_days": 2,
            "nights": 1,
            "rooms_needed": 1,
            "daily_target_hint_inr": 5000,
            "key_constraints": ["Vegetarian"],
        },
        "DestinationResearchOut": {
            "overview": "Historic Pink City in Rajasthan.",
            "recommended_neighborhoods": ["MI Road", "Bani Park"],
            "best_time_notes": "Winter mornings.",
            "practical_tips": ["Start early at Amber Fort."],
        },
        "TransportationOut": {
            "summary": "Budget train",
            "items": [
                {
                    "title": "Train Arrival",
                    "description": "Budget rail",
                    "location_name": "Jaipur Junction",
                    "estimated_unit_cost_inr": 400,
                    "duration_minutes": 60,
                }
            ],
        },
        "AccommodationOut": {
            "summary": "Guesthouse vs hostel",
            "selected": {
                "title": "Pink City Boutique Hotel",
                "description": "Comfortable hotel",
                "neighborhood": "Bani Park",
                "stay_type": "hotel",
                "pricing_unit": "per_room_per_night",
                "estimated_nightly_cost_inr": hotel_nightly,
                "cost_tier": "mid_range",
            },
            "budget_alternative": {
                "title": "Jaipur Youth Hostel Dorm",
                "description": "Budget dorm beds",
                "neighborhood": "MI Road",
                "stay_type": "dormitory",
                "pricing_unit": "per_bed_per_night",
                "estimated_nightly_cost_inr": alt_nightly,
                "cost_tier": "economy",
            },
        },
        "FoodOut": {
            "summary": "Affordable veg thali",
            "meals": [
                {
                    "day_number": 1,
                    "meal_type": "lunch",
                    "title": "Local Veg Thali",
                    "description": "Traditional meal",
                    "location_name": "MI Road",
                    "start_time_hhmm": "13:00",
                    "estimated_cost_per_person_inr": 250,
                },
                {
                    "day_number": 2,
                    "meal_type": "dinner",
                    "title": "Rooftop Veg Supper",
                    "description": "Evening dinner",
                    "location_name": "Bani Park",
                    "start_time_hhmm": "19:30",
                    "estimated_cost_per_person_inr": 300,
                },
            ],
        },
        "ActivityOut": {
            "summary": "Forts and markets",
            "day_themes": [
                {"day_number": 1, "theme_title": "Amber Fort Day"},
                {"day_number": 2, "theme_title": "Old City Markets"},
            ],
            "activities": [
                {
                    "day_number": 1,
                    "title": "Amber Fort Visit",
                    "description": "Hilltop fort in Jaipur",
                    "location_name": "Amber",
                    "start_time_hhmm": "09:30",
                    "duration_minutes": 120,
                    "estimated_cost_per_person_inr": 100,
                },
                {
                    "day_number": 2,
                    "title": "Hawa Mahal Stroll",
                    "description": "Pink facade view",
                    "location_name": "Badi Chaupar",
                    "start_time_hhmm": "10:00",
                    "duration_minutes": 60,
                    "estimated_cost_per_person_inr": 50,
                },
            ],
        },
        "BudgetCommentaryOut": {
            "feasibility_note": "Checked by Python Decimal.",
            "biggest_cost_driver": "accommodation",
            "saving_suggestions": ["Switch to dorm beds."],
        },
        "OptimizerOut": {
            "rationale": "Checked cheaper alternatives.",
            "adjustments": [],
        },
    }[schema_name]


def test_langgraph_stategraph_is_compiled_with_all_9_nodes() -> None:
    builder = build_trip_graph()
    assert builder is not None
    assert hasattr(TRIP_GRAPH, "invoke")
    graph_nodes = set(TRIP_GRAPH.get_graph().nodes.keys())
    for node_name in GRAPH_NODE_NAMES:
        assert node_name in graph_nodes, f"Missing LangGraph node: {node_name}"


def test_langgraph_within_budget_skips_optimizer(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_gen(sys_p, user_p, schema_cls, **kwargs):
        data = _mock_payload(schema_cls.__name__, hotel_nightly=2000.0)
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=25,
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    result = llm_agent_planner.generate_real_llm_plan(
        origin_city="Delhi",
        destination_name="Jaipur",
        start_date=date(2027, 2, 14),
        end_date=date(2027, 2, 15),
        traveler_count=2,
        target_budget=Decimal(15000),
        research_provider=_NoopResearch(),
    )
    node_trace = [e.agent_name for e in result.events]
    assert set(GRAPH_NODE_NAMES[:-1]).issubset(set(node_trace))
    assert "itinerary_optimizer" not in node_trace
    assert [e.event_seq for e in result.events] == list(range(1, len(result.events) + 1))
    assert result.budget.status == "within_budget"
    assert any("LangGraph StateGraph" in w for w in result.warnings)


def test_langgraph_over_budget_routes_to_optimizer_and_rechecks(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_gen(sys_p, user_p, schema_cls, **kwargs):
        data = _mock_payload(schema_cls.__name__, hotel_nightly=9000.0, alt_nightly=800.0)
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=30,
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    result = llm_agent_planner.generate_real_llm_plan(
        origin_city="Delhi",
        destination_name="Jaipur",
        start_date=date(2027, 2, 14),
        end_date=date(2027, 2, 15),
        traveler_count=2,
        target_budget=Decimal(7000),
        research_provider=_NoopResearch(),
    )
    assert result.optimization_iterations == 1
    assert any(e.agent_name == "itinerary_optimizer" for e in result.events)
    assert result.budget.status == "within_budget"
    assert result.budget.grand_total <= Decimal("7000.00")


def test_langgraph_infeasible_budget_stops_honestly_over_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_gen(sys_p, user_p, schema_cls, **kwargs):
        data = _mock_payload(schema_cls.__name__, hotel_nightly=15000.0, alt_nightly=14000.0)
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=20,
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    result = llm_agent_planner.generate_real_llm_plan(
        origin_city="Delhi",
        destination_name="Jaipur",
        start_date=date(2027, 2, 14),
        end_date=date(2027, 2, 15),
        traveler_count=2,
        target_budget=Decimal(5000),
        research_provider=_NoopResearch(),
    )
    assert result.optimization_iterations <= 4
    assert result.budget.status == "over_budget"
    assert any("OVER BUDGET" in w for w in result.warnings)
