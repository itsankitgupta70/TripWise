"""Tests verifying that TripWise AI uses a REAL compiled LangGraph StateGraph."""

from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal
from threading import Lock
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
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


def test_one_day_plan_keeps_all_generated_items_on_its_only_day(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_gen(system_prompt, user_prompt, schema_cls, **kwargs):
        data = _mock_payload(schema_cls.__name__)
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
        end_date=date(2027, 2, 14),
        traveler_count=3,
        target_budget=Decimal(50000),
        research_provider=_NoopResearch(),
    )

    assert len(result.days) == 1
    assert result.days[0]["calendar_date"] == date(2027, 2, 14)
    assert {item.day_number for item in result.items} == {1}


def test_planner_does_not_return_a_successful_plan_when_day_coverage_stays_sparse(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def sparse_gen(system_prompt, user_prompt, schema_cls, **kwargs):
        data = _mock_payload(schema_cls.__name__)
        if schema_cls.__name__ == "FoodOut":
            data["meals"] = data["meals"][:1]
        elif schema_cls.__name__ == "ActivityOut":
            data["activities"] = data["activities"][:1]
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=20,
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", sparse_gen)
    with pytest.raises(ValueError, match="omitted itinerary day"):
        llm_agent_planner.generate_real_llm_plan(
            origin_city="Delhi",
            destination_name="Jaipur",
            start_date=date(2027, 2, 14),
            end_date=date(2027, 2, 21),
            traveler_count=3,
            target_budget=Decimal(100000),
            research_provider=_NoopResearch(),
        )


def test_planner_rejects_prohibited_open_fire_activities(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_gen(system_prompt, user_prompt, schema_cls, **kwargs):
        data = _mock_payload(schema_cls.__name__)
        if schema_cls.__name__ == "ActivityOut":
            data["activities"][0]["title"] = "Beach Bonfire"
            data["activities"][0]["description"] = "Gather around an open fire."
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=20,
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    with pytest.raises(ValueError, match="Prohibited open-fire activity"):
        llm_agent_planner.generate_real_llm_plan(
            origin_city="Delhi",
            destination_name="Jaipur",
            start_date=date(2027, 2, 14),
            end_date=date(2027, 2, 15),
            traveler_count=2,
            target_budget=Decimal(50000),
            research_provider=_NoopResearch(),
        )


def test_eight_day_plan_repairs_sparse_agents_and_persists_each_day(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    non_vec = [table for name, table in Base.metadata.tables.items() if name != "research_document_chunks"]
    Base.metadata.create_all(engine, tables=non_vec)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(llm_agent_planner, "get_research_provider", lambda: _NoopResearch())
    call_counts = {"FoodOut": 0, "ActivityOut": 0}
    call_lock = Lock()

    def fake_gen(system_prompt, user_prompt, schema_cls, **kwargs):
        data = _mock_payload(schema_cls.__name__, hotel_nightly=2000.0)
        if schema_cls.__name__ == "TransportationOut":
            data["items"] = [
                {
                    "title": "Budget Rail",
                    "description": "Outbound rail option",
                    "location_name": "Jaipur Junction",
                    "estimated_unit_cost_inr": 400,
                    "duration_minutes": 60,
                },
                {
                    "title": "Intercity Bus",
                    "description": "Alternative outbound bus",
                    "location_name": "Jaipur Bus Stand",
                    "estimated_unit_cost_inr": 700,
                    "duration_minutes": 90,
                },
            ]
        elif schema_cls.__name__ == "AccommodationOut":
            data["selected"] = {
                "title": "Jaipur Dormitory",
                "description": "Shared dormitory beds",
                "neighborhood": "MI Road",
                "stay_type": "dormitory",
                "pricing_unit": "per_bed_per_night",
                "estimated_nightly_cost_inr": 300,
                "cost_tier": "budget",
            }
        if schema_cls.__name__ in call_counts:
            with call_lock:
                call_counts[schema_cls.__name__] += 1
                attempt = call_counts[schema_cls.__name__]
            if attempt == 1:
                if schema_cls.__name__ == "FoodOut":
                    data["meals"] = data["meals"][:1]
                else:
                    data["activities"] = data["activities"][:1]
            elif schema_cls.__name__ == "FoodOut":
                meal_template = data["meals"][0]
                data["meals"] = [
                    {
                        **meal_template,
                        "day_number": day_number,
                        "title": f"Local meal on day {day_number}",
                    }
                    for day_number in range(1, 9)
                ]
            else:
                activity_template = data["activities"][0]
                data["activities"] = [
                    {
                        **activity_template,
                        "day_number": day_number,
                        "title": f"Local attraction on day {day_number}",
                    }
                    for day_number in range(1, 9)
                ]
                data["day_themes"] = [
                    {"day_number": day_number, "theme_title": f"Day {day_number} theme"}
                    for day_number in range(1, 9)
                ]
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=25,
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    assert client.post("/api/v1/guest/session").status_code == 201
    start_date = date(2027, 2, 14)

    created = client.post(
        "/api/v1/trips",
        json={
            "origin_city": "Delhi",
            "destination_name": "Jaipur",
            "start_date": start_date.isoformat(),
            "end_date": (start_date + timedelta(days=7)).isoformat(),
            "traveler_count": 3,
            "total_budget": 100000,
            "currency": "INR",
        },
    )
    assert created.status_code == 201
    trip_id = created.json()["id"]

    planned = client.post(f"/api/v1/trips/{trip_id}/plan")
    assert planned.status_code == 200
    detail = client.get(f"/api/v1/trips/{trip_id}").json()

    assert len(detail["days"]) == 8
    for day_number, day in enumerate(detail["days"], start=1):
        assert day["day_number"] == day_number
        assert day["calendar_date"] == (start_date + timedelta(days=day_number - 1)).isoformat()
        categories = {item["category"] for item in day["items"]}
        assert {"food", "activity"}.issubset(categories)

    stay = next(
        item
        for day in detail["days"]
        for item in day["items"]
        if item["category"] == "accommodation"
    )
    assert stay["allocation_scope"] == "trip"
    assert stay["stay_nights"] == 7
    assert stay["check_in_date"] == start_date.isoformat()
    assert stay["check_out_date"] == (start_date + timedelta(days=7)).isoformat()
    assert stay["quantity"] == 21
    assert Decimal(stay["total_cost"]) == Decimal("6300.00")

    transport_options = [
        item
        for day in detail["days"]
        for item in day["items"]
        if item["category"] == "transport"
    ]
    assert len(transport_options) == 2
    assert sum(item["is_selected"] for item in transport_options) == 1
    assert next(item for item in transport_options if item["is_selected"])["title"] == "Budget Rail"

    # Explicitly cover the requested tab days after a persisted GET response.
    for day_number in (1, 2, 3, 8):
        day = detail["days"][day_number - 1]
        assert any(item["category"] == "food" for item in day["items"])
        assert any(item["category"] == "activity" for item in day["items"])

    food_record = next(
        record for record in detail["latest_agent_run"]["records"]
        if record["agent_name"] == "food"
    )
    activity_record = next(
        record for record in detail["latest_agent_run"]["records"]
        if record["agent_name"] == "activity"
    )
    assert food_record["output_summary"]["scheduled_days"] == list(range(1, 9))
    assert activity_record["output_summary"]["scheduled_days"] == list(range(1, 9))
    assert food_record["output_summary"]["coverage_repair_attempts"] == 1
    assert activity_record["output_summary"]["coverage_repair_attempts"] == 1

    selected_item_sum = sum(
        (
            Decimal(item["total_cost"])
            for day in detail["days"]
            for item in day["items"]
            if item["is_selected"]
        ),
        Decimal("0.00"),
    )
    budget = detail["latest_budget"]
    category_sum = sum(
        (
            Decimal(budget["transport_total"]),
            Decimal(budget["accommodation_total"]),
            Decimal(budget["food_total"]),
            Decimal(budget["activities_total"]),
        ),
        Decimal("0.00"),
    )
    assert selected_item_sum == category_sum
    assert Decimal(budget["grand_total"]) == selected_item_sum + Decimal(budget["contingency_total"])
    budget_response = client.get(f"/api/v1/trips/{trip_id}/budget")
    assert budget_response.status_code == 200
    breakdown = budget_response.json()
    assert len(breakdown["by_day"]) == 8
    assert Decimal(breakdown["daily_total"]) == Decimal("9600.00")
    assert Decimal(breakdown["trip_level_total"]) == Decimal("6300.00")
    assert Decimal(breakdown["daily_total"]) + Decimal(breakdown["trip_level_total"]) == category_sum
    assert Decimal(budget["transport_total"]) == Decimal("1200.00")

    bus_option = next(item for item in transport_options if item["title"] == "Intercity Bus")
    switched = client.patch(
        f"/api/v1/trips/{trip_id}/items/{bus_option['id']}",
        json={"is_selected": True},
    )
    assert switched.status_code == 200
    switched_detail = client.get(f"/api/v1/trips/{trip_id}").json()
    switched_options = [
        item
        for day in switched_detail["days"]
        for item in day["items"]
        if item["category"] == "transport"
    ]
    assert [item["title"] for item in switched_options if item["is_selected"]] == ["Intercity Bus"]
    switched_budget = switched_detail["latest_budget"]
    assert Decimal(switched_budget["transport_total"]) == Decimal("2100.00")
    switched_breakdown = client.get(f"/api/v1/trips/{trip_id}/budget").json()
    assert Decimal(switched_breakdown["daily_total"]) == Decimal("10500.00")
    assert (
        Decimal(switched_breakdown["daily_total"])
        + Decimal(switched_breakdown["trip_level_total"])
        == sum(
            (
                Decimal(switched_budget["transport_total"]),
                Decimal(switched_budget["accommodation_total"]),
                Decimal(switched_budget["food_total"]),
                Decimal(switched_budget["activities_total"]),
            ),
            Decimal("0.00"),
        )
    )

    day_four = switched_detail["days"][3]
    for item in day_four["items"]:
        removed = client.delete(f"/api/v1/trips/{trip_id}/items/{item['id']}")
        assert removed.status_code == 200
    empty_detail = client.get(f"/api/v1/trips/{trip_id}").json()
    assert empty_detail["days"][3]["day_number"] == 4
    assert empty_detail["days"][3]["items"] == []
    empty_breakdown = client.get(f"/api/v1/trips/{trip_id}/budget").json()
    assert Decimal(empty_breakdown["by_day"][3]["total"]) == Decimal("0.00")
    assert empty_breakdown["by_day"][3]["item_count"] == 0

    locked_activity = next(
        item
        for item in switched_detail["days"][1]["items"]
        if item["category"] == "activity"
    )
    locked = client.patch(
        f"/api/v1/trips/{trip_id}/items/{locked_activity['id']}",
        json={"is_locked": True},
    )
    assert locked.status_code == 200
    replanned = client.post(f"/api/v1/trips/{trip_id}/plan")
    assert replanned.status_code == 200
    assert any(
        item["title"] == locked_activity["title"] and item["is_locked"]
        for day in replanned.json()["days"]
        for item in day["items"]
    )
    assert call_counts == {"FoodOut": 3, "ActivityOut": 3}

    app.dependency_overrides.clear()
    engine.dispose()
