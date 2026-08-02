"""Observability smoke tests — metrics, health ready, request id."""

from __future__ import annotations

from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app, raise_server_exceptions=False)


def test_metrics_endpoint() -> None:
    # Warm a request so instrumentator has samples
    client.get("/api/v1/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    body = response.text
    assert "http_requests_total" in body or "http_request_duration_seconds" in body


def test_health_live() -> None:
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_ready_shape() -> None:
    response = client.get("/api/v1/health/ready")
    assert response.status_code in {200, 503}
    body = response.json()
    assert "checks" in body
    assert "postgresql" in body["checks"]
    assert "redis" in body["checks"]


def test_request_id_header() -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "test-req-123"})
    assert response.headers.get("X-Request-ID") == "test-req-123"


def test_root_lists_observability_links() -> None:
    body = client.get("/").json()
    assert body["metrics"] == "/metrics"
    assert "ready" in body["ready"]
