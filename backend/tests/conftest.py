"""Shared pytest fixtures for CloudPilot backend tests."""

from __future__ import annotations

import uuid
from collections.abc import Generator

import pytest
from app.database.session import engine
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError


def db_available() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False


@pytest.fixture(scope="session")
def client() -> Generator[TestClient, None, None]:
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def require_db() -> None:
    if not db_available():
        pytest.skip("PostgreSQL unavailable")


@pytest.fixture
def auth_headers(client: TestClient, require_db: None) -> dict[str, str]:
    """Register a fresh org/user and return Authorization headers."""
    slug = f"org-{uuid.uuid4().hex[:10]}"
    payload = {
        "email": f"{slug}@example.com",
        "password": "SecurePass1",
        "full_name": "Test Owner",
        "organization_name": f"Org {slug}",
        "organization_slug": slug,
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201, response.text
    token = response.json()["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}
