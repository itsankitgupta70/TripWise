"""Tests for Authentication, Guest Mode, Ownership Isolation, and Guest Migration."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app
from app.models.user import User


@pytest.fixture()
def isolated_client() -> tuple[TestClient, sessionmaker]:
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
    yield client, TestSession
    engine.dispose()


def _trip_payload(dest: str = "Jaipur") -> dict:
    return {
        "origin_city": "Delhi",
        "destination_name": dest,
        "start_date": "2027-02-10",
        "end_date": "2027-02-12",
        "traveler_count": 2,
        "total_budget": 15000,
        "currency": "INR",
    }


def test_register_login_hash_duplicate_and_logout(isolated_client) -> None:
    client, SessionLocal = isolated_client

    # Invalid email rejected
    r_bad = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "password": "StrongPassword123!", "full_name": "Bad"},
    )
    assert r_bad.status_code == 422

    invalid_password = "onlylowercase123"
    r_invalid_password = client.post(
        "/api/v1/auth/register",
        json={
            "email": "invalid-password@example.com",
            "password": invalid_password,
            "full_name": "Invalid Password",
        },
    )
    assert r_invalid_password.status_code == 422
    details = r_invalid_password.json()["error"]["details"]
    assert details[0]["loc"] == ["body", "password"]
    assert {"type", "loc", "msg"} == set(details[0])
    assert invalid_password not in r_invalid_password.text

    # Register succeeds & hashes password with Argon2id
    r_reg = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "StrongPassword123!", "full_name": "Alice"},
    )
    assert r_reg.status_code == 201
    assert "password" not in r_reg.text.lower() or "password_hash" not in r_reg.text.lower()

    with SessionLocal() as db:
        u = db.query(User).filter(User.email == "alice@example.com").one()
        assert u.password_hash.startswith("$argon2id$")
        assert u.password_hash != "StrongPassword123!"

    # Duplicate email rejected
    r_dup = client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "password": "StrongPassword123!", "full_name": "Alice"},
    )
    assert r_dup.status_code in (400, 409)

    # Logout clears session
    r_out = client.post("/api/v1/auth/logout")
    assert r_out.status_code == 200
    assert client.get("/api/v1/auth/me").json()["authenticated"] is False

    # Wrong password rejected
    r_bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword!"},
    )
    assert r_bad_pw.status_code == 401

    # Valid login succeeds
    r_login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "StrongPassword123!"},
    )
    assert r_login.status_code == 200
    assert client.get("/api/v1/auth/me").json()["authenticated"] is True


def test_guest_session_trip_isolation_and_migration_on_register(isolated_client) -> None:
    client, _ = isolated_client

    # Unauthenticated trip access blocked (401)
    assert client.get("/api/v1/trips").status_code == 401
    assert client.post("/api/v1/trips", json=_trip_payload()).status_code == 401

    # Create Guest 1 session & trip
    r_g1 = client.post("/api/v1/guest/session")
    assert r_g1.status_code == 201
    g1_cookie = r_g1.cookies.get("guest_token")
    assert g1_cookie

    r_t1 = client.post("/api/v1/trips", json=_trip_payload("Mumbai"))
    assert r_t1.status_code == 201
    t1_id = r_t1.json()["id"]

    # Registering while holding guest session migrates guest trips automatically
    r_reg = client.post(
        "/api/v1/auth/register",
        json={"email": "migrated@example.com", "password": "StrongPassword123!", "full_name": "Guest User"},
    )
    assert r_reg.status_code == 201
    assert "1 guest trips migrated" in r_reg.json()["message"]

    # Migrated trip is now owned by the new account and still accessible
    r_list = client.get("/api/v1/trips")
    assert r_list.status_code == 200
    assert [t["id"] for t in r_list.json()] == [t1_id]


def test_user_to_user_trip_ownership_isolation(isolated_client) -> None:
    client, _ = isolated_client

    # Alice creates a trip
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice2@example.com", "password": "StrongPassword123!", "full_name": "Alice"},
    )
    t_alice = client.post("/api/v1/trips", json=_trip_payload("Udaipur")).json()["id"]
    client.post("/api/v1/auth/logout")

    # Bob registers and tries to access/delete Alice's trip -> 404 (no leak!)
    client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "password": "StrongPassword123!", "full_name": "Bob"},
    )
    assert client.get("/api/v1/trips").json() == []
    assert client.get(f"/api/v1/trips/{t_alice}").status_code == 404
    assert client.delete(f"/api/v1/trips/{t_alice}").status_code == 404
    assert client.get(f"/api/v1/trips/{t_alice}/budget").status_code == 404
    assert client.get(f"/api/v1/trips/{t_alice}/export/pdf").status_code == 404


def test_provider_endpoints_require_admin(isolated_client) -> None:
    client, SessionLocal = isolated_client
    provider_requests = [
        ("GET", "/api/v1/providers/status", None),
        ("POST", "/api/v1/providers/keys", {"provider": "groq", "api_key": "test-key-123"}),
        ("DELETE", "/api/v1/providers/keys/groq/1", None),
        ("POST", "/api/v1/providers/groq/toggle", {"enabled": False}),
        ("POST", "/api/v1/providers/test", {"provider": "groq"}),
    ]

    def assert_provider_access_denied(expected_status: int) -> None:
        for method, path, payload in provider_requests:
            response = client.request(method, path, json=payload) if payload else client.request(method, path)
            assert response.status_code == expected_status, f"{method} {path}: {response.text}"

    assert_provider_access_denied(401)

    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "provider-user@example.com",
            "password": "StrongPassword123!",
            "full_name": "Provider User",
        },
    )
    assert response.status_code == 201
    assert_provider_access_denied(403)

    with SessionLocal() as db:
        user = db.query(User).filter_by(email="provider-user@example.com").one()
        user.role = "admin"
        db.commit()

    assert client.get("/api/v1/providers/status").status_code == 200


def test_admin_can_promote_existing_user_with_session_csrf(isolated_client) -> None:
    client, SessionLocal = isolated_client
    promotion_path = "/api/v1/admin/users/promote"
    demotion_path = "/api/v1/admin/users/demote"
    payload = {"email": "promoted@example.com"}

    assert client.post(promotion_path, json=payload).status_code == 401
    assert client.post(demotion_path, json=payload).status_code == 401

    target_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": payload["email"],
            "password": "StrongPassword123!",
            "full_name": "Promoted User",
        },
    )
    assert target_response.status_code == 201
    assert client.post(promotion_path, json=payload).status_code == 403
    assert client.post(demotion_path, json=payload).status_code == 403
    assert client.post("/api/v1/auth/logout").status_code == 200

    admin_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "administrator@example.com",
            "password": "StrongPassword123!",
            "full_name": "Administrator",
        },
    )
    assert admin_response.status_code == 201

    with SessionLocal() as db:
        admin = db.query(User).filter_by(email="administrator@example.com").one()
        admin.role = "admin"
        db.commit()

    assert client.post(promotion_path, json=payload).status_code == 403
    csrf_response = client.get("/api/v1/auth/csrf")
    assert csrf_response.status_code == 200
    csrf_token = csrf_response.json()["csrf_token"]

    promoted = client.post(
        promotion_path,
        json=payload,
        headers={"X-CSRF-Token": csrf_token},
    )
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "admin"
    assert promoted.json()["email"] == payload["email"]
    assert client.post(demotion_path, json=payload).status_code == 403

    already_admin = client.post(
        promotion_path,
        json=payload,
        headers={"X-CSRF-Token": csrf_token},
    )
    assert already_admin.status_code == 200
    assert already_admin.json()["message"] == "User is already an administrator."

    demoted = client.post(
        demotion_path,
        json=payload,
        headers={"X-CSRF-Token": csrf_token},
    )
    assert demoted.status_code == 200
    assert demoted.json()["role"] == "user"
    assert demoted.json()["message"] == "User demoted to standard user."

    already_user = client.post(
        demotion_path,
        json=payload,
        headers={"X-CSRF-Token": csrf_token},
    )
    assert already_user.status_code == 200
    assert already_user.json()["message"] == "User is not an administrator."

    self_demotion = client.post(
        demotion_path,
        json={"email": "administrator@example.com"},
        headers={"X-CSRF-Token": csrf_token},
    )
    assert self_demotion.status_code == 409

    with SessionLocal() as db:
        target = db.query(User).filter_by(email=payload["email"]).one()
        assert target.role == "user"
