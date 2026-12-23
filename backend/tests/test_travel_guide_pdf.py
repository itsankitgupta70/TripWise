"""API and PDF-rendering tests for persisted travel guide exports."""

from datetime import date, time
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.operations import ResearchDocument
from app.models.trip import Destination, ItineraryDay, ItineraryItem, Trip


@pytest.fixture
def pdf_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    tables = [table for name, table in Base.metadata.tables.items() if name != "research_document_chunks"]
    Base.metadata.create_all(engine, tables=tables)
    test_session = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        assert client.post("/api/v1/guest/session").status_code == 201
        yield client, test_session
    app.dependency_overrides.clear()
    engine.dispose()


def _create_eight_day_trip(client: TestClient, test_session) -> str:
    response = client.post(
        "/api/v1/trips",
        json={
            "title": "Mumbai in Eight Days",
            "origin_city": "Gonda",
            "destination_name": "Mumbai",
            "start_date": "2027-01-14",
            "end_date": "2027-01-21",
            "traveler_count": 3,
            "total_budget": 20000,
            "currency": "INR",
            "pace": "packed",
        },
    )
    assert response.status_code == 201
    trip_id = response.json()["id"]

    with test_session() as db:
        trip = db.get(Trip, UUID(trip_id))
        assert trip is not None
        destination = Destination(
            slug="pdf-test-mumbai",
            name="Mumbai",
            state_or_region="Maharashtra",
            country="India",
            summary="Persisted destination for PDF export tests.",
            currency="INR",
        )
        db.add(destination)
        db.flush()
        trip.destination_id = destination.id
        days = []
        for day_number in range(1, 9):
            day = ItineraryDay(
                trip_id=trip.id,
                day_number=day_number,
                calendar_date=date(2027, 1, 14 + day_number - 1),
                theme_title=f"Saved theme {day_number}",
                notes="Saved offline note." if day_number == 8 else None,
            )
            db.add(day)
            days.append(day)
        db.flush()

        stay = ItineraryItem(
            day_id=days[0].id,
            sort_order=0,
            category="accommodation",
            title="Royal Inn Dormitory",
            description="Budget dormitory stay.",
            location_name="Colaba",
            unit_cost=Decimal("300.00"),
            quantity=21,
            total_cost=Decimal("6300.00"),
            cost_tier="budget",
            provenance="estimated",
            source_url="https://booking.example.test/royal-inn",
            metadata_json={
                "allocation_scope": "trip",
                "check_in_date": "2027-01-14",
                "check_out_date": "2027-01-21",
                "stay_nights": 7,
                "address": "Colaba, Mumbai",
            },
        )
        selected_transport = ItineraryItem(
            day_id=days[0].id,
            sort_order=1,
            category="transport",
            title="Gonda to Mumbai by Indian Railways",
            description="Sleeper class option.",
            start_time=time(8, 0),
            location_name="Mumbai",
            unit_cost=Decimal("900.00"),
            quantity=3,
            total_cost=Decimal("2700.00"),
            cost_tier="budget",
            provenance="estimated",
            source_url="https://rail.example.test/tickets",
            metadata_json={"allocation_scope": "daily", "is_selected": True},
        )
        alternative_transport = ItineraryItem(
            day_id=days[0].id,
            sort_order=2,
            category="transport",
            title="Gonda to Mumbai by Intercity Bus",
            description="Alternative, not selected.",
            location_name="Mumbai",
            unit_cost=Decimal("1200.00"),
            quantity=3,
            total_cost=Decimal("3600.00"),
            cost_tier="budget",
            provenance="estimated",
            source_url="https://bus.example.test/tickets",
            metadata_json={"allocation_scope": "daily", "is_selected": False},
        )
        food = ItineraryItem(
            day_id=days[1].id,
            sort_order=0,
            category="food",
            title="Vada Pav and Masala Chai",
            description="Saved meal suggestion for ₹70 per person.",
            start_time=time(9, 0),
            unit_cost=Decimal("70.00"),
            quantity=3,
            total_cost=Decimal("210.00"),
            cost_tier="budget",
            provenance="estimated",
            metadata_json={"allocation_scope": "daily"},
        )
        first_activity = ItineraryItem(
            day_id=days[1].id,
            sort_order=1,
            category="activity",
            title="Gateway of India Walk",
            description="Walk around the saved landmark.",
            start_time=time(10, 0),
            duration_minutes=90,
            location_name="Gateway of India",
            latitude=18.9220,
            longitude=72.8347,
            unit_cost=Decimal("100.00"),
            quantity=3,
            total_cost=Decimal("300.00"),
            cost_tier="budget",
            provenance="web_researched",
            source_url="https://tourism.example.test/gateway",
            metadata_json={
                "allocation_scope": "daily",
                "address": "Apollo Bandar, Mumbai",
                "written_directions": "Walk from the saved Colaba location.",
            },
        )
        second_activity = ItineraryItem(
            day_id=days[1].id,
            sort_order=2,
            category="activity",
            title="CST Architecture Walk",
            description=None,
            location_name=None,
            latitude=None,
            longitude=None,
            unit_cost=Decimal("150.00"),
            quantity=3,
            total_cost=Decimal("450.00"),
            cost_tier="budget",
            provenance="estimated",
            source_url=None,
            metadata_json={"allocation_scope": "daily"},
        )
        third_day_activity = ItineraryItem(
            day_id=days[2].id,
            sort_order=0,
            category="activity",
            title="Bandra Promenade Walk",
            description="A saved evening walk.",
            location_name="Bandra Promenade",
            unit_cost=Decimal("100.00"),
            quantity=3,
            total_cost=Decimal("300.00"),
            cost_tier="budget",
            provenance="estimated",
            metadata_json={"allocation_scope": "daily"},
        )
        db.add_all(
            [
                stay,
                selected_transport,
                alternative_transport,
                food,
                first_activity,
                second_activity,
                third_day_activity,
                ResearchDocument(
                    destination_id=destination.id,
                    title="Mumbai visitor information",
                    source_type="web_researched",
                    source_url="https://research.example.test/mumbai",
                    content_hash="a" * 64,
                ),
                ResearchDocument(
                    destination_id=destination.id,
                    title="Private source",
                    source_type="web_researched",
                    source_url="https://research.example.test/private?token=DO_NOT_EXPORT",
                    content_hash="b" * 64,
                ),
            ]
        )
        db.commit()
    return trip_id


def test_eight_day_pdf_uses_saved_items_links_and_budget(pdf_client) -> None:
    client, test_session = pdf_client
    trip_id = _create_eight_day_trip(client, test_session)

    budget_response = client.post(
        f"/api/v1/trips/{trip_id}/budget/recalculate",
        json={"contingency_percent": 5},
    )
    assert budget_response.status_code == 200
    budget = budget_response.json()
    assert budget["accommodation_total"] == "6300.00"
    assert budget["transport_total"] == "2700.00"
    assert budget["food_total"] == "210.00"
    assert budget["activities_total"] == "1050.00"
    assert budget["contingency_total"] == "513.00"
    assert budget["grand_total"] == "10773.00"
    assert budget["per_person_total"] == "3591.00"

    budget_breakdown = client.get(f"/api/v1/trips/{trip_id}/budget")
    assert budget_breakdown.status_code == 200
    assert budget_breakdown.json()["latest"] == budget

    response = client.get(f"/api/v1/trips/{trip_id}/export/pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == (
        'attachment; filename="tripwise-travel-guide.pdf"'
    )
    openapi = client.get("/openapi.json").json()
    pdf_content_type = openapi["paths"]["/api/v1/trips/{trip_id}/export/pdf"]["get"][
        "responses"
    ]["200"]["content"]
    assert "application/pdf" in pdf_content_type
    assert response.content.startswith(b"%PDF-")
    assert response.content.endswith(b"%%EOF\n")
    assert b"Day 8 | Saved theme 8" in response.content
    assert b"Persisted destination for PDF export tests." in response.content
    assert b"Maharashtra, India" in response.content
    assert b"Gateway of India Walk" in response.content
    assert b"CST Architecture Walk" in response.content
    assert b"Bandra Promenade Walk" in response.content
    assert b"Check-in: 2027-01-14" in response.content
    assert b"Check-out: 2027-01-21" in response.content
    assert b"Nights: 7" in response.content
    assert b"Location: Not saved." in response.content
    assert b"Description not saved." in response.content
    assert b"Saved meal suggestion for INR 70 per person." in response.content
    assert b"INR 10,773.00" in response.content
    assert b"INR 3,591.00" in response.content
    assert b"Intercity Bus" in response.content
    assert b"alternative only, excluded from totals" in response.content
    assert b"Google Maps location" in response.content
    assert b"Written directions:" in response.content
    assert b"/URI" in response.content
    assert b"https://www.google.com/maps/search/" in response.content
    assert b"https://www.google.com/maps/dir/" in response.content
    assert b"18.922000%2C72.834700" in response.content
    assert b"https://booking.example.test/royal-inn" in response.content
    assert b"https://research.example.test/mumbai" in response.content
    assert b"https://tourism.example.test/gateway" in response.content
    assert b"https://bus.example.test/tickets" in response.content
    assert b"DO_NOT_EXPORT" not in response.content
    research_link_section = response.content.split(b"Research and booking links", 1)[1]
    assert b"CST Architecture Walk" not in research_link_section
    assert b"not saved" in response.content


def test_pdf_export_returns_404_for_missing_trip(pdf_client) -> None:
    client, _ = pdf_client
    response = client.get(f"/api/v1/trips/{uuid4()}/export/pdf")
    assert response.status_code == 404
