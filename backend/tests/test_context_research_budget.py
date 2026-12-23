"""Automated tests for TripContext, Tavily research abstraction, strict Decimal budget
constraints, 4-iteration optimizer, destination relevance validation, and locked items.

All LLM and Tavily calls are mocked so tests consume zero API quota.
"""

from __future__ import annotations

import json
from datetime import date, time
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.config import Settings
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.operations import ResearchDocument
from app.services import llm_agent_planner
from app.services.budget_engine import (
    compute_available_planned_spend,
    normalize_total_budget,
)
from app.services.llm_agent_planner import RealPlannedItem
from app.services.llm_service import LLMResponse
from app.services.relevance_validator import validate_itinerary
from app.services.research_service import (
    ResearchBundle,
    ResearchResultItem,
    TavilyResearchProvider,
)
from app.services.trip_context import TripContext


class _FakeResearchProvider:
    name = "tavily"

    def __init__(self, bundle: ResearchBundle) -> None:
        self._bundle = bundle

    def search_destination(self, destination: str, **kwargs: Any) -> ResearchBundle:
        return self._bundle


def _mumbai_research_bundle() -> ResearchBundle:
    return ResearchBundle(
        provider="tavily",
        status="completed",
        destination="Mumbai",
        retrieved_at="2026-12-22T17:00:00+00:00",
        results=[
            ResearchResultItem(
                category="attraction",
                name="Gateway of India Official Info",
                location="Mumbai",
                description="Iconic waterfront arch in Colaba, Mumbai. Free entry.",
                price_text=None,
                extracted_price_inr=None,
                price_status="unknown",
                source_url="https://example.org/mumbai/gateway-of-india",
                retrieved_at="2026-12-22T17:00:00+00:00",
            ),
            ResearchResultItem(
                category="accommodation",
                name="Zostel Mumbai Budget Hostel",
                location="Mumbai",
                description="Affordable dorm beds and private rooms in Andheri/Colaba.",
                price_text="₹900",
                extracted_price_inr=900.0,
                price_status="researched",
                source_url="https://example.org/mumbai/budget-hostel",
                retrieved_at="2026-12-22T17:00:00+00:00",
            ),
        ],
    )


def _mock_mumbai_llm_payloads(schema_name: str, *, hotel_nightly: float = 9500.0, alt_nightly: float = 900.0, fake_url: str | None = None) -> dict[str, Any]:
    return {
        "SupervisorOut": {"strategy_summary": "Budget-first Mumbai city break", "focus_areas": ["Colaba", "Marine Drive"]},
        "RequirementOut": {
            "normalized_destination": "Mumbai",
            "num_days": 2,
            "nights": 1,
            "rooms_needed": 2,
            "daily_target_hint_inr": 9500,
            "key_constraints": ["Total cap INR 20000 for 3 travelers"],
        },
        "DestinationResearchOut": {
            "overview": "Coastal metropolis with colonial architecture and vibrant street food.",
            "recommended_neighborhoods": ["Colaba", "Fort", "Bandra"],
            "best_time_notes": "Pleasant winter weather.",
            "practical_tips": ["Use Mumbai Local Train and BEST buses."],
        },
        "TransportationOut": {
            "summary": "Budget train and local transit",
            "items": [
                {
                    "title": "Train Arrival & Mumbai Local Pass",
                    "description": "Affordable rail arrival and suburban pass",
                    "location_name": "CSMT Mumbai",
                    "estimated_unit_cost_inr": 800,
                    "duration_minutes": 60,
                    "source_url": fake_url,
                }
            ],
        },
        "AccommodationOut": {
            "summary": "Compared hotel vs hostel dorm",
            "selected": {
                "title": "Grand Harbour Luxury Hotel",
                "description": "Expensive waterfront hotel",
                "neighborhood": "Colaba",
                "stay_type": "hotel",
                "pricing_unit": "per_room_per_night",
                "estimated_nightly_cost_inr": hotel_nightly,
                "cost_tier": "premium",
                "source_url": fake_url,
            },
            "budget_alternative": {
                "title": "Colaba Backpackers Hostel Dorm",
                "description": "Clean budget dormitory beds",
                "neighborhood": "Colaba",
                "stay_type": "dormitory",
                "pricing_unit": "per_bed_per_night",
                "estimated_nightly_cost_inr": alt_nightly,
                "cost_tier": "economy",
                "source_url": "https://example.org/mumbai/budget-hostel",
            },
            "compared_options": [
                {
                    "title": "Grand Harbour Luxury Hotel",
                    "description": "Expensive waterfront hotel",
                    "neighborhood": "Colaba",
                    "stay_type": "hotel",
                    "pricing_unit": "per_room_per_night",
                    "estimated_nightly_cost_inr": hotel_nightly,
                    "cost_tier": "premium",
                },
                {
                    "title": "Colaba Backpackers Hostel Dorm",
                    "description": "Clean budget dormitory beds",
                    "neighborhood": "Colaba",
                    "stay_type": "dormitory",
                    "pricing_unit": "per_bed_per_night",
                    "estimated_nightly_cost_inr": alt_nightly,
                    "cost_tier": "economy",
                },
            ],
        },
        "FoodOut": {
            "summary": "Affordable Mumbai street food",
            "meals": [
                {
                    "day_number": 1,
                    "meal_type": "lunch",
                    "title": "Vada Pav & Misal at Local Eatery",
                    "description": "Classic vegetarian Mumbai lunch",
                    "location_name": "Fort, Mumbai",
                    "start_time_hhmm": "13:00",
                    "estimated_cost_per_person_inr": 250,
                },
                {
                    "day_number": 2,
                    "meal_type": "dinner",
                    "title": "South Indian Tiffin Dinner",
                    "description": "Budget veg dinner",
                    "location_name": "Matunga, Mumbai",
                    "start_time_hhmm": "19:30",
                    "estimated_cost_per_person_inr": 300,
                },
            ],
        },
        "ActivityOut": {
            "summary": "Mumbai waterfront & heritage highlights",
            "day_themes": [
                {"day_number": 1, "theme_title": "South Mumbai Waterfront"},
                {"day_number": 2, "theme_title": "Art Deco & Local Markets"},
            ],
            "activities": [
                {
                    "day_number": 1,
                    "title": "Gateway of India & Promenade",
                    "description": "Historic waterfront landmark in Colaba, Mumbai.",
                    "location_name": "Colaba, Mumbai",
                    "start_time_hhmm": "09:30",
                    "duration_minutes": 90,
                    "estimated_cost_per_person_inr": 0,
                    "source_url": "https://example.org/mumbai/gateway-of-india",
                },
                {
                    "day_number": 2,
                    "title": "Marine Drive Sunset Walk",
                    "description": "Free evening walk along Queen's Necklace in Mumbai.",
                    "location_name": "Marine Drive, Mumbai",
                    "start_time_hhmm": "17:30",
                    "duration_minutes": 60,
                    "estimated_cost_per_person_inr": 0,
                },
            ],
        },
        "BudgetCommentaryOut": {
            "feasibility_note": "Checked against INR 20000 total cap.",
            "biggest_cost_driver": "accommodation",
            "saving_suggestions": ["Switch to hostel dorms."],
        },
        "OptimizerOut": {
            "rationale": "No further affordable replacements available.",
            "adjustments": [],
        },
    }[schema_name]


# 1 & 9: ₹20,000 total budget for 3 travelers + exact contingency reserve B / 1.05
def test_trip_context_20000_total_for_3_travelers_and_contingency() -> None:
    ctx = TripContext.build(
        origin="Pune",
        destination="Mumbai",
        start_date=date(2027, 2, 1),
        end_date=date(2027, 2, 2),
        traveler_count=3,
        budget_amount=Decimal(20000),
        budget_scope="total",
        contingency_percent=Decimal(5),
    )
    assert ctx.total_budget == Decimal("20000.00")
    assert ctx.per_person_budget == Decimal("6666.67")
    assert ctx.available_planned_spend == Decimal("19047.62")
    assert compute_available_planned_spend(Decimal(20000), Decimal(5)) == Decimal("19047.62")
    assert ctx.is_budget_tight is True
    assert "Do NOT treat INR 20000.00 as per-person" in ctx.to_prompt_block()


# 2: Explicit distinction between total vs per_person budget scope
def test_budget_scope_prevents_per_person_misinterpretation() -> None:
    assert normalize_total_budget(Decimal(20000), "total", 3) == Decimal("20000.00")
    assert normalize_total_budget(Decimal(20000), "per_person", 3) == Decimal("60000.00")


# 3, 4, 6, 12: Expensive hotel replaced by hostel, Mumbai-specific, optimized within budget, fake URL stripped
def test_expensive_hotel_replaced_by_hostel_and_fake_url_stripped(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_gen(system_prompt, user_prompt, schema_cls, **kwargs):
        data = _mock_mumbai_llm_payloads(
            schema_cls.__name__,
            hotel_nightly=9500.0,
            alt_nightly=900.0,
            fake_url="https://fake-invented-site.invalid/hotel",
        )
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=50,
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    result = llm_agent_planner.generate_real_llm_plan(
        origin_city="Pune",
        destination_name="Mumbai",
        start_date=date(2027, 2, 1),
        end_date=date(2027, 2, 2),
        traveler_count=3,
        target_budget=Decimal(20000),
        budget_scope="total",
        research_provider=_FakeResearchProvider(_mumbai_research_bundle()),
    )
    # Initial hotel: 9500*2 rooms = 19000 + transport 2400 + food 1650 = 23050 + 5% = 24202.50 (OVER BUDGET)
    # Swapped to dorm: 900*3 beds = 2700 + transport 2400 + food 1650 = 6750 + 5% = 7087.50 (WITHIN BUDGET!)
    assert result.optimization_iterations == 1
    assert len(result.swap_history) == 1
    assert result.budget.status == "within_budget"
    assert result.budget.grand_total <= Decimal("20000.00")

    acc = next(i for i in result.items if i.category == "accommodation")
    assert "Hostel" in acc.title
    assert acc.provenance == "web_researched"
    assert acc.source_url == "https://example.org/mumbai/budget-hostel"

    # Fabricated URL on transport MUST be stripped and marked estimated!
    trn = next(i for i in result.items if i.category == "transport")
    assert trn.source_url is None
    assert trn.provenance == "estimated"

    # Mumbai-specific attraction kept and valid
    assert result.validation_report is not None
    assert result.validation_report["is_valid"] is True
    assert any("Gateway of India" in i.title for i in result.items)


# 5: Honestly stays over_budget when no feasible alternative exists
def test_over_budget_stays_honest_when_unfeasible(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_gen(system_prompt, user_prompt, schema_cls, **kwargs):
        data = _mock_mumbai_llm_payloads(schema_cls.__name__, hotel_nightly=15000.0, alt_nightly=12000.0)
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=40,
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    result = llm_agent_planner.generate_real_llm_plan(
        origin_city="Pune",
        destination_name="Mumbai",
        start_date=date(2027, 2, 1),
        end_date=date(2027, 2, 2),
        traveler_count=3,
        target_budget=Decimal(10000),
        budget_scope="total",
        research_provider=_FakeResearchProvider(_mumbai_research_bundle()),
    )
    assert result.budget.status == "over_budget"
    assert result.budget.grand_total > Decimal("10000.00")
    assert any("OVER BUDGET" in w for w in result.warnings)


# 7: Destination mismatch rejected
def test_destination_mismatch_is_rejected() -> None:
    fake_items = [
        RealPlannedItem(
            day_number=1,
            sort_order=1,
            category="activity",
            title="Hawa Mahal Photo Stop",
            description="Pink Palace in Jaipur",
            start_time=time(10, 0),
            duration_minutes=60,
            location_name="Jaipur",
            unit_cost=Decimal(50),
            quantity=2,
            cost_tier="budget",
            source_url="https://invented.example/bad",
        )
    ]
    report = validate_itinerary(
        destination="Mumbai",
        expected_days=2,
        expected_nights=1,
        traveler_count=2,
        days=[{"day_number": 1}, {"day_number": 2}],
        items=fake_items,
        valid_research_urls=set(),
    )
    assert report.is_valid is False
    assert any("Destination mismatch" in issue for issue in report.issues)
    assert any("Unverified/fabricated source URL" in issue for issue in report.issues)


# 8: Missing Tavily key / missing prices handled honestly
def test_missing_tavily_key_returns_unavailable_without_fake_data() -> None:
    s = Settings(_env_file=None, tavily_api_key="")
    bundle = TavilyResearchProvider(settings=s).search_destination("Mumbai")
    assert bundle.status == "unavailable"
    assert bundle.results == []
    assert bundle.warning is not None
    assert "TAVILY_API_KEY" in bundle.warning


# 11: User-locked items are NEVER replaced during optimization
def test_locked_items_are_never_replaced(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_gen(system_prompt, user_prompt, schema_cls, **kwargs):
        data = _mock_mumbai_llm_payloads(schema_cls.__name__, hotel_nightly=9500.0, alt_nightly=900.0)
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=40,
        )

    locked_stay = RealPlannedItem(
        day_number=1,
        sort_order=0,
        category="accommodation",
        title="User Locked Heritage Stay",
        description="Must not be replaced",
        start_time=time(14, 0),
        duration_minutes=30,
        location_name="Colaba",
        unit_cost=Decimal(12000),
        quantity=1,
        cost_tier="premium",
        provenance="user_added",
        is_locked=True,
    )
    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    result = llm_agent_planner.generate_real_llm_plan(
        origin_city="Pune",
        destination_name="Mumbai",
        start_date=date(2027, 2, 1),
        end_date=date(2027, 2, 2),
        traveler_count=3,
        target_budget=Decimal(15000),
        budget_scope="total",
        research_provider=_FakeResearchProvider(_mumbai_research_bundle()),
        locked_items=[locked_stay],
    )
    acc_items = [i for i in result.items if i.category == "accommodation"]
    assert len(acc_items) == 1
    assert acc_items[0].title == "User Locked Heritage Stay"
    assert acc_items[0].is_locked is True


# 10: Reopening trip retrieves saved itinerary, source_url, and research_documents from DB
def test_reopen_trip_retrieves_saved_itinerary_and_research(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    non_vec = [t for name, t in Base.metadata.tables.items() if name != "research_document_chunks"]
    Base.metadata.create_all(engine, tables=non_vec)
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    def fake_gen(system_prompt, user_prompt, schema_cls, **kwargs):
        data = _mock_mumbai_llm_payloads(schema_cls.__name__, hotel_nightly=9500.0, alt_nightly=900.0)
        return schema_cls.model_validate(data), LLMResponse(
            content=json.dumps(data),
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=40,
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    monkeypatch.setattr(
        llm_agent_planner,
        "get_research_provider",
        lambda settings=None: _FakeResearchProvider(_mumbai_research_bundle()),
    )

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    assert client.post("/api/v1/guest/session").status_code == 201

    r_create = client.post(
        "/api/v1/trips",
        json={
            "origin_city": "Pune",
            "destination_name": "Mumbai",
            "start_date": "2027-02-01",
            "end_date": "2027-02-02",
            "traveler_count": 3,
            "total_budget": 20000,
            "currency": "INR",
        },
    )
    assert r_create.status_code == 201
    trip_id = r_create.json()["id"]

    r_plan = client.post(f"/api/v1/trips/{trip_id}/plan")
    assert r_plan.status_code == 200

    r_reopen = client.get(f"/api/v1/trips/{trip_id}")
    assert r_reopen.status_code == 200
    reopened = r_reopen.json()
    assert reopened["latest_budget"]["status"] == "within_budget"
    assert Decimal(reopened["latest_budget"]["grand_total"]) <= Decimal("20000.00")

    all_items = [it for d in reopened["days"] for it in d["items"]]
    assert any(it["source_url"] == "https://example.org/mumbai/gateway-of-india" for it in all_items)

    with TestSession() as db:
        docs = db.execute(select(ResearchDocument)).scalars().all()
        assert len(docs) == 2

    engine.dispose()
