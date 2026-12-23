"""Pytest tests for Phase 05 backend core, config, ORM metadata, and health routes."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401
from app.core.config import DEFAULT_JWT_SECRET_KEY, Settings
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    app = create_app()
    return TestClient(app)


def test_settings_approved_defaults() -> None:
    s = Settings(_env_file=None)
    assert s.default_currency == "INR"
    assert s.default_contingency_percent == 5
    assert s.embedding_provider == "ollama"
    assert s.embedding_model == "nomic-embed-text"
    assert s.embedding_dim == 768
    assert s.provider_priority_list == [
        "cloudflare",
        "groq",
        "gemini",
        "openrouter",
        "nvidia_nim",
        "cohere",
        "sambanova",
        "bytez",
        "huggingface",
    ]


def test_settings_rejects_mismatched_embedding_dim() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, embedding_dim=1536)


def test_settings_normalizes_currency() -> None:
    s = Settings(_env_file=None, default_currency=" inr ")
    assert s.default_currency == "INR"


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_settings_rejects_default_jwt_secret_outside_development(app_env: str) -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(
            _env_file=None,
            app_env=app_env,
            jwt_secret_key=DEFAULT_JWT_SECRET_KEY,
        )


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_settings_rejects_short_jwt_secret_outside_development(app_env: str) -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(_env_file=None, app_env=app_env, jwt_secret_key="short-secret")


def test_settings_accepts_configured_jwt_secret_in_production() -> None:
    settings = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret_key="a" * 64,
    )
    assert settings.app_env == "production"


def test_health_endpoint(client: TestClient) -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["default_currency"] == "INR"
    assert body["default_contingency_percent"] == 5
    assert body["embedding_model"] == "nomic-embed-text"
    assert body["embedding_dim"] == 768
    from app.core.config import get_settings

    assert body["llm_provider_order"] == get_settings().provider_priority_list
    # Ensure no secrets leak
    assert "api_key" not in str(body).lower()
    assert "password" not in str(body).lower()


def test_readiness_returns_503_when_db_unavailable(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1.endpoints import health as health_mod

    def fail_check(_engine):
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(health_mod, "check_database_ready", fail_check)
    res = client.get("/api/v1/health/ready")
    assert res.status_code == 503
    assert res.json() == {
        "status": "not_ready",
        "database": "unavailable",
        "pgvector": "unknown",
    }


def test_readiness_returns_200_when_db_and_vector_ok(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1.endpoints import health as health_mod

    monkeypatch.setattr(
        health_mod, "check_database_ready", lambda _e: {"database": True, "pgvector": True}
    )
    res = client.get("/api/v1/health/ready")
    assert res.status_code == 200
    assert res.json() == {"status": "ready", "database": "ok", "pgvector": "ok"}


def test_readiness_returns_200_when_pgvector_unavailable(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1.endpoints import health as health_mod

    monkeypatch.setattr(
        health_mod, "check_database_ready", lambda _e: {"database": True, "pgvector": False}
    )
    res = client.get("/api/v1/health/ready")
    assert res.status_code == 200
    assert res.json() == {"status": "ready", "database": "ok", "pgvector": "unavailable"}


def test_get_db_dependency_closes_session() -> None:
    gen = get_db()
    session = next(gen)
    assert session is not None
    with pytest.raises(StopIteration):
        next(gen)


def test_error_envelope_for_404(client: TestClient) -> None:
    res = client.get("/api/v1/nonexistent")
    assert res.status_code == 404
    body = res.json()
    assert body["error"]["code"] == "HTTP_404"


def test_metadata_contains_all_approved_tables_and_constraints() -> None:
    expected_tables = {
        "users",
        "user_preferences",
        "refresh_tokens",
        "destinations",
        "trips",
        "travelers",
        "itinerary_days",
        "itinerary_items",
        "budget_estimates",
        "agent_runs",
        "agent_execution_records",
        "research_documents",
        "research_document_chunks",
    }
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))

    # Verify monetary columns use Numeric (never Float)
    budget_table = Base.metadata.tables["budget_estimates"]
    for col_name in (
        "target_budget",
        "transport_total",
        "accommodation_total",
        "food_total",
        "activities_total",
        "contingency_total",
        "grand_total",
        "variance",
        "per_person_total",
    ):
        assert budget_table.c[col_name].type.__class__.__name__ == "Numeric"

    # Verify pgvector 768-dim column
    chunk_col = Base.metadata.tables["research_document_chunks"].c["embedding"]
    assert getattr(chunk_col.type, "dim", None) == 768

    # Verify SSE event replay unique constraint exists
    record_constraints = {
        c.name for c in Base.metadata.tables["agent_execution_records"].constraints if c.name
    }
    assert "uq_agent_records_run_seq" in record_constraints


def test_isolated_sqlite_engine_creates_non_vector_tables() -> None:
    # Verifies ORM definitions & foreign keys cleanly on an isolated in-memory engine
    eng = create_engine("sqlite:///:memory:")
    non_vector_tables = [
        t for name, t in Base.metadata.tables.items() if name != "research_document_chunks"
    ]
    Base.metadata.create_all(eng, tables=non_vector_tables)
    created = set(inspect(eng).get_table_names())
    assert "users" in created
    assert "trips" in created
    assert "budget_estimates" in created
    Session = sessionmaker(bind=eng)
    with Session() as db:
        assert db.is_active
    eng.dispose()
