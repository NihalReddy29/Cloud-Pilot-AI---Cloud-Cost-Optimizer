"""API tests — forecast analytics and recommendations list."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.api


def test_forecast_analytics(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get(
        "/api/v1/forecast/analytics",
        headers=auth_headers,
        params={"days": 30},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert "historical" in body
    assert "predictions" in body
    assert "trend" in body
    assert "breakdown" in body
    assert body["window_days"] == 30


def test_recommendations_list(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get(
        "/api/v1/recommendations",
        headers=auth_headers,
        params={"page": 1, "page_size": 5},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert isinstance(body["items"], list)
    assert body["meta"]["page_size"] == 5


def test_reports_list(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/reports", headers=auth_headers)
    assert response.status_code == 200, response.text
    assert "items" in response.json()
