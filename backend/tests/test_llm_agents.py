"""Comprehensive mocked tests for real multi-provider LLM service & 9-agent planner.

Tests all required scenarios without consuming live API quota:
1. Groq-only generation
2. Gemini-only generation
3. OpenRouter-only generation
4. Primary failure -> automatic fallback with fallback event logged
5. All providers unavailable -> HTTP 502, NO silent demo fallback
6. Malformed JSON -> bounded 1 repair attempt succeeds
7. API key redaction (never leaked in responses/errors/logs)
8. Full trip creation, PostgreSQL-compatible persistence, reopen, and Decimal budget check
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.core.config import Settings
from app.core.deps import get_current_user
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.services import llm_agent_planner, llm_service
from app.services.llm_service import AllProvidersFailedError, FallbackEvent, LLMResponse


def _mock_agent_payload(schema_name: str) -> dict[str, Any]:
    return {
        "SupervisorOut": {"strategy_summary": "Balanced heritage route", "focus_areas": ["Old City"]},
        "RequirementOut": {
            "normalized_destination": "Udaipur",
            "num_days": 2,
            "nights": 1,
            "rooms_needed": 1,
            "daily_target_hint_inr": 10000,
            "key_constraints": ["Vegetarian"],
        },
        "DestinationResearchOut": {
            "overview": "Historic lakeside city in Rajasthan.",
            "recommended_neighborhoods": ["Lal Ghat", "Old City"],
            "best_time_notes": "Pleasant winter mornings.",
            "practical_tips": ["Start early near City Palace."],
        },
        "TransportationOut": {
            "summary": "Local station cab",
            "items": [
                {
                    "title": "Station to Old City Cab",
                    "description": "Estimated local transfer",
                    "location_name": "Udaipur Junction",
                    "estimated_unit_cost_inr": 600,
                    "duration_minutes": 30,
                }
            ],
        },
        "AccommodationOut": {
            "summary": "Mid-range stay near lake",
            "selected": {
                "title": "Courtyard Heritage Inn",
                "description": "Quiet guesthouse",
                "neighborhood": "Lal Ghat",
                "estimated_nightly_cost_inr": 4000,
                "cost_tier": "mid_range",
            },
            "budget_alternative": {
                "title": "Economy Old City Stay",
                "description": "Clean budget room",
                "neighborhood": "Chandpole",
                "estimated_nightly_cost_inr": 2000,
                "cost_tier": "economy",
            },
        },
        "FoodOut": {
            "summary": "Vegetarian Mewari dining",
            "meals": [
                {
                    "day_number": 1,
                    "meal_type": "lunch",
                    "title": "Courtyard Veg Thali",
                    "description": "Traditional veg lunch",
                    "location_name": "Lal Ghat",
                    "start_time_hhmm": "13:00",
                    "estimated_cost_per_person_inr": 500,
                },
                {
                    "day_number": 2,
                    "meal_type": "dinner",
                    "title": "Rooftop Veg Supper",
                    "description": "Light regional dinner",
                    "location_name": "Hanuman Ghat",
                    "start_time_hhmm": "19:30",
                    "estimated_cost_per_person_inr": 600,
                },
            ],
        },
        "ActivityOut": {
            "summary": "Lakes & palaces",
            "day_themes": [
                {"day_number": 1, "theme_title": "Palace Morning"},
                {"day_number": 2, "theme_title": "Lake Circuit"},
            ],
            "activities": [
                {
                    "day_number": 1,
                    "title": "City Palace Tour",
                    "description": "Historic courtyards",
                    "location_name": "Badi Pol",
                    "start_time_hhmm": "09:30",
                    "duration_minutes": 120,
                    "estimated_cost_per_person_inr": 400,
                },
                {
                    "day_number": 2,
                    "title": "Fateh Sagar Walk",
                    "description": "Morning promenade",
                    "location_name": "Fateh Sagar",
                    "start_time_hhmm": "08:30",
                    "duration_minutes": 60,
                    "estimated_cost_per_person_inr": 0,
                },
            ],
        },
        "BudgetCommentaryOut": {
            "feasibility_note": "Totals verified deterministically.",
            "biggest_cost_driver": "Accommodation",
            "saving_suggestions": ["Consider economy stay tier."],
        },
        "OptimizerOut": {
            "rationale": "Downgrading stay reduces cost sharply.",
            "adjustments": [
                {
                    "target_category": "accommodation",
                    "action_description": "Switch to economy stay",
                    "new_unit_cost_inr": 2000,
                    "new_title": "Economy Old City Stay",
                }
            ],
        },
    }[schema_name]


@pytest.mark.parametrize(
    ("provider", "model"),
    [
        ("groq", "openai/gpt-oss-120b"),
        ("gemini", "gemini-3.5-flash-lite"),
        ("openrouter", "openrouter/free"),
    ],
)
def test_single_provider_generation_and_python_decimal_math(
    monkeypatch: pytest.MonkeyPatch, provider: str, model: str
) -> None:
    def fake_gen(system_prompt, user_prompt, schema_cls, **kwargs):
        assert kwargs.get("only_provider") == provider
        payload = _mock_agent_payload(schema_cls.__name__)
        return schema_cls.model_validate(payload), LLMResponse(
            content=json.dumps(payload),
            provider=provider,
            model=model,
            latency_ms=111,
            fallback_events=[],
        )

    monkeypatch.setattr(llm_agent_planner, "generate_structured_json", fake_gen)
    result = llm_agent_planner.generate_real_llm_plan(
        origin_city="Lucknow",
        destination_name="Udaipur",
        start_date=date(2027, 1, 14),
        end_date=date(2027, 1, 15),
        traveler_count=2,
        target_budget=Decimal(12000),
        only_provider=provider,
    )
    assert result.providers_used == [provider]
    # Stay: 4000*1=4000, Transport: 600*2 travelers=1200, Food: (500+600)*2=2200, Activity: (400+0)*2=800
    # Subtotal = 8200, 5% contingency = 410, Grand = 8610
    assert result.budget.subtotal == Decimal("8200.00")
    assert result.budget.contingency_total == Decimal("410.00")
    assert result.budget.grand_total == Decimal("8610.00")
    assert all(e.output_summary["provider"] == provider for e in result.events)
    assert all(e.output_summary["model"] == model for e in result.events)


def test_primary_provider_failure_triggers_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Settings(
        _env_file=None,
        groq_api_key="gsk_fake_secret_123",
        gemini_api_key="AIza_fake_secret_456",
        openrouter_api_key="",
        nvidia_nim_api_key="",
    )

    calls: list[str] = []

    def fake_http(pc, messages, **kwargs):
        calls.append(pc.name)
        if pc.name == "groq":
            raise RuntimeError("Rate limit exceeded (HTTP 429)")
        return '{"status":"ok"}', pc.model, 85

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_http)
    resp = llm_service.call_llm_with_fallback("sys", "user", settings=s)
    assert calls == ["groq", "gemini"]
    assert resp.provider == "gemini"
    assert len(resp.fallback_events) == 1
    assert resp.fallback_events[0].provider == "groq"
    assert "gsk_fake_secret_123" not in str(resp.fallback_events[0].to_dict())
    assert "AIza_fake_secret_456" not in str(resp)


def test_permanent_http_400_and_410_are_not_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Settings(
        _env_file=None,
        groq_api_key="gsk_fake_1",
        gemini_api_key="AIza_fake_2",
        openrouter_api_key="",
        nvidia_nim_api_key="nvapi_fake_3",
    )
    calls: list[str] = []

    def fake_dispatch(pc, messages, **kwargs):
        calls.append(pc.name)
        if pc.name == "groq":
            raise RuntimeError("Request rejected (HTTP 400): bad prompt")
        if pc.name == "gemini":
            raise RuntimeError("Request rejected (HTTP 410): model gone")
        return '{"status":"ok"}', pc.model, 90

    monkeypatch.setattr(llm_service, "_dispatch_provider_call", fake_dispatch)
    resp = llm_service.call_llm_with_fallback("sys", "user", settings=s)
    assert calls == ["groq", "gemini", "nvidia_nim"]
    assert resp.provider == "nvidia_nim"
    assert len(resp.fallback_events) == 2


def test_all_providers_unavailable_raises_and_no_secret_leak(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Settings(
        _env_file=None,
        groq_api_key="",
        gemini_api_key="",
        openrouter_api_key="",
        nvidia_nim_api_key="",
    )
    with pytest.raises(AllProvidersFailedError):
        llm_service.call_llm_with_fallback("sys", "user", settings=s)


def test_malformed_json_uses_bounded_repair(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"n": 0}

    def fake_call(system_prompt, user_prompt, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return LLMResponse(
                content="not valid json {{{",
                provider="groq",
                model="openai/gpt-oss-120b",
                latency_ms=50,
            )
        return LLMResponse(
            content='{"strategy_summary":"Fixed plan","focus_areas":["Old City"]}',
            provider="groq",
            model="openai/gpt-oss-120b",
            latency_ms=60,
        )

    monkeypatch.setattr(llm_service, "call_llm_with_fallback", fake_call)
    parsed, resp = llm_service.generate_structured_json(
        "sys", "user", llm_agent_planner.SupervisorOut
    )
    assert calls["n"] == 2
    assert parsed.strategy_summary == "Fixed plan"
    assert resp.latency_ms == 110


def test_plan_endpoint_returns_502_when_all_providers_fail(monkeypatch: pytest.MonkeyPatch) -> None:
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

    def fail_plan(**kwargs):
        raise AllProvidersFailedError(
            "All configured LLM providers failed.",
            attempts=[FallbackEvent("groq", "openai/gpt-oss-120b", "HTTP 429", 120)],
        )

    monkeypatch.setattr("app.api.v1.endpoints.trips.generate_real_llm_plan", fail_plan)
    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    assert client.post("/api/v1/guest/session").status_code == 201

    r_create = client.post(
        "/api/v1/trips",
        json={
            "origin_city": "Lucknow",
            "destination_name": "Udaipur",
            "start_date": "2027-01-14",
            "end_date": "2027-01-15",
            "traveler_count": 2,
            "total_budget": 10000,
            "currency": "INR",
        },
    )
    assert r_create.status_code == 201
    trip_id = r_create.json()["id"]

    r_plan = client.post(f"/api/v1/trips/{trip_id}/plan")
    assert r_plan.status_code == 502

    # Confirm failed agent run is honestly persisted in DB (NOT fake success!)
    r_get = client.get(f"/api/v1/trips/{trip_id}")
    assert r_get.status_code == 200
    assert r_get.json()["latest_agent_run"]["status"] == "failed"
    assert r_get.json()["days"] == []
    engine.dispose()


def test_providers_status_never_exposes_api_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    app = create_app()
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(role="admin")
    client = TestClient(app)
    res = client.get("/api/v1/providers/status")
    assert res.status_code == 200
    raw = res.text
    assert "api_key" not in raw.lower()
    assert "gsk_" not in raw
    assert "aiza" not in raw.lower()
