"""Pytest tests for deterministic budget math, demo optimizer loop, and MVP trip APIs."""

from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.services.budget_engine import BudgetLineItem, calculate_budget
from app.services.demo_planner import generate_deterministic_demo_plan


def test_budget_engine_exact_decimal_math() -> None:
    summary = calculate_budget(
        [
            BudgetLineItem("accommodation", Decimal("3000.00"), 3),  # 9000.00
            BudgetLineItem("food", Decimal("550.50"), 4),            # 2202.00
            BudgetLineItem("activity", Decimal("400.00"), 2),        # 800.00
            BudgetLineItem("transport", Decimal("998.00"), 1),       # 998.00
        ],
        target_budget=Decimal("15000.00"),
        traveler_count=2,
        contingency_percent=Decimal(5),
    )
    assert summary.subtotal == Decimal("13000.00")
    assert summary.contingency_total == Decimal("650.00")
    assert summary.grand_total == Decimal("13650.00")
    assert summary.variance == Decimal("1350.00")
    assert summary.per_person_total == Decimal("6825.00")
    assert summary.status == "within_budget"


def test_demo_planner_triggers_optimizer_when_over_budget() -> None:
    result = generate_deterministic_demo_plan(
        destination_name="Udaipur",
        start_date=date(2027, 1, 14),
        end_date=date(2027, 1, 17),
        traveler_count=2,
        target_budget=Decimal("26000.00"),
        pace="balanced",
        dietary_preferences=["Vegetarian"],
    )
    assert len(result.days) == 4
    assert result.optimization_iterations >= 1
    assert len(result.swap_history) >= 1
    assert any(e.agent_name == "itinerary_optimizer" for e in result.events)
    assert any("Deterministic Demo Planner" in w for w in result.warnings)


def test_mvp_trip_end_to_end_flow_isolated_db() -> None:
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

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    assert client.post("/api/v1/guest/session").status_code == 201

    # 1. Create trip
    r_create = client.post(
        "/api/v1/trips",
        json={
            "origin_city": "Lucknow",
            "destination_name": "Udaipur",
            "start_date": "2027-01-14",
            "end_date": "2027-01-16",
            "traveler_count": 2,
            "total_budget": 30000,
            "currency": "INR",
            "pace": "balanced",
            "dietary_preferences": ["Vegetarian"],
            "interests": ["Heritage"],
        },
    )
    assert r_create.status_code == 201
    trip_id = r_create.json()["id"]

    # 2. Generate explicit deterministic demo plan (?mode=demo)
    r_plan = client.post(f"/api/v1/trips/{trip_id}/plan?mode=demo")
    assert r_plan.status_code == 200
    detail = r_plan.json()
    assert detail["status"] == "planned"
    assert len(detail["days"]) == 3
    assert detail["latest_budget"] is not None
    assert len(detail["latest_agent_run"]["records"]) >= 8

    # 3. Budget explorer breakdown
    r_bud = client.get(f"/api/v1/trips/{trip_id}/budget")
    assert r_bud.status_code == 200
    assert len(r_bud.json()["by_day"]) == 3
    assert len(r_bud.json()["by_category"]) == 5

    # 4. Toggle lock on first item & verify recalculation
    first_item_id = detail["days"][0]["items"][0]["id"]
    r_patch = client.patch(
        f"/api/v1/trips/{trip_id}/items/{first_item_id}",
        json={"is_locked": True},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["days"][0]["items"][0]["is_locked"] is True

    # 5. List saved trips
    r_list = client.get("/api/v1/trips")
    assert r_list.status_code == 200
    assert any(t["id"] == trip_id for t in r_list.json())

    # 6. Delete trip
    r_del = client.delete(f"/api/v1/trips/{trip_id}")
    assert r_del.status_code == 204
    engine.dispose()
