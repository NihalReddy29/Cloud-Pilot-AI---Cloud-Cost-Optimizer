"""API tests for authentication flows."""

from __future__ import annotations

import uuid

import pytest
from app.database.session import engine
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

client = TestClient(app)


def _db_available() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False


pytestmark = pytest.mark.skipif(not _db_available(), reason="PostgreSQL unavailable")


def _unique_slug() -> str:
    return f"org-{uuid.uuid4().hex[:10]}"


def _register_payload() -> dict:
    slug = _unique_slug()
    return {
        "email": f"{slug}@example.com",
        "password": "SecurePass1",
        "full_name": "Test Owner",
        "organization_name": f"Org {slug}",
        "organization_slug": slug,
    }


def test_register_login_me_admin_refresh_logout() -> None:
    payload = _register_payload()

    register = client.post("/api/v1/auth/register", json=payload)
    assert register.status_code == 201, register.text
    body = register.json()
    assert body["user"]["role"] == "owner"
    assert body["tokens"]["access_token"]
    assert body["tokens"]["refresh_token"]

    access = body["tokens"]["access_token"]

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == payload["email"]

    admin = client.get(
        "/api/v1/auth/admin/ping",
        headers={"Authorization": f"Bearer {access}"},
    )
    assert admin.status_code == 200

    login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200
    login_refresh = login.json()["tokens"]["refresh_token"]

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_refresh},
    )
    assert refreshed.status_code == 200
    new_refresh = refreshed.json()["refresh_token"]
    assert new_refresh != login_refresh

    # Rotated token cannot be reused
    reuse = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login_refresh},
    )
    assert reuse.status_code == 401

    logout = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_refresh},
    )
    assert logout.status_code == 200

    after_logout = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": new_refresh},
    )
    assert after_logout.status_code == 401


def test_me_requires_auth() -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_login_rejects_bad_password() -> None:
    payload = _register_payload()
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    response = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": "WrongPass1"},
    )
    assert response.status_code == 401
