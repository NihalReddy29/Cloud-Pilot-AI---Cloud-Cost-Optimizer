"""API tests — dashboard and resources require auth."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.api


def test_dashboard_requires_auth(client: TestClient) -> None:
    response = client.get("/api/v1/dashboard/summary")
    assert response.status_code in {401, 403}
    body = response.json()
    assert "error" in body
    assert "code" in body


def test_dashboard_summary_ok(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/v1/dashboard/summary", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert "kpis" in body
    assert "resource_count" in body["kpis"]
    assert "estimated_monthly_cost" in body["kpis"]


def test_resources_list_paginated(client: TestClient, auth_headers: dict[str, str]) -> None:
    response = client.get(
        "/api/v1/resources",
        headers=auth_headers,
        params={"page": 1, "page_size": 10, "sort_by": "monthly_cost_estimate"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert "items" in body
    assert "meta" in body
    assert body["meta"]["page"] == 1
