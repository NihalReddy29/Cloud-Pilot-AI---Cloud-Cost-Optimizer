"""Tests for REST API conventions — OpenAPI, errors, pagination helpers."""

from __future__ import annotations

from app.api.pagination import Page, PaginationParams
from app.core.exceptions import NotFoundError, ValidationAppError
from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app, raise_server_exceptions=False)


def test_openapi_available() -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    body = response.json()
    assert body["info"]["title"] == "CloudPilot AI"
    paths = body["paths"]
    for path in (
        "/api/v1/health",
        "/api/v1/dashboard/summary",
        "/api/v1/resources",
        "/api/v1/forecast",
        "/api/v1/recommendations",
        "/api/v1/anomalies",
        "/api/v1/reports",
    ):
        assert path in paths, f"missing OpenAPI path {path}"
    tags = {t["name"] for t in body.get("tags", [])}
    assert "Dashboard" in tags
    assert "Resources" in tags
    assert "Reports" in tags


def test_docs_ui() -> None:
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200


def test_validation_error_envelope() -> None:
    # Auth register with invalid email → 422 validation envelope
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email",
            "password": "short",
            "full_name": "x",
            "organization_name": "Org",
            "organization_slug": "bad slug!",
        },
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "validation_error"
    assert "error" in body
    assert "request_id" in body
    assert response.headers.get("X-Request-ID")


def test_http_error_envelope_for_missing_auth() -> None:
    response = client.get("/api/v1/dashboard/summary")
    assert response.status_code in {401, 403}
    body = response.json()
    assert "error" in body
    assert "code" in body


def test_page_helper() -> None:
    page = Page.from_parts(
        [{"id": 1}, {"id": 2}],
        total=5,
        pagination=PaginationParams(page=1, page_size=2),
    )
    assert page.meta.total == 5
    assert page.meta.has_next is True
    assert page.meta.has_prev is False
    assert len(page.items) == 2


def test_app_error_types() -> None:
    err = NotFoundError("missing")
    assert err.status_code == 404
    assert err.code == "not_found"
    verr = ValidationAppError("bad", details={"field": "x"})
    assert verr.status_code == 422
