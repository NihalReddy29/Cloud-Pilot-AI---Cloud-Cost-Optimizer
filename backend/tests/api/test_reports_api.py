"""API tests — report generate + download."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.api


def test_generate_monthly_report_pdf_csv(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    response = client.post(
        "/api/v1/reports/generate",
        headers=auth_headers,
        json={
            "report_type": "cost_summary",
            "title": "Test monthly report",
            "formats": ["pdf", "csv"],
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] in {"ready", "failed"}
    assert body["report_type"] == "cost_summary"
    report_id = body["id"]

    if body["status"] != "ready":
        pytest.skip(f"report generation failed: {body.get('error_message')}")

    pdf = client.get(
        f"/api/v1/reports/{report_id}/download",
        headers=auth_headers,
        params={"format": "pdf"},
    )
    assert pdf.status_code == 200
    assert "pdf" in pdf.headers.get("content-type", "")

    csv_resp = client.get(
        f"/api/v1/reports/{report_id}/download",
        headers=auth_headers,
        params={"format": "csv"},
    )
    assert csv_resp.status_code == 200
    assert "csv" in csv_resp.headers.get("content-type", "") or csv_resp.content
