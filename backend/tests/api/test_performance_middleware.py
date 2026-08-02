"""API tests — security headers, compression, rate limiting."""

from __future__ import annotations

import pytest
from app.core.config import settings
from fastapi.testclient import TestClient

pytestmark = pytest.mark.api


def test_security_headers_present(client: TestClient) -> None:
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert "strict-origin" in (response.headers.get("Referrer-Policy") or "")
    assert response.headers.get("Content-Security-Policy")


def test_health_cache_control(client: TestClient) -> None:
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    cache = response.headers.get("Cache-Control", "")
    assert "max-age" in cache


def test_cors_preflight(client: TestClient) -> None:
    origin = settings.CORS_ORIGINS[0]
    response = client.options(
        "/api/v1/health/live",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization",
        },
    )
    assert response.status_code in {200, 204}
    assert response.headers.get("access-control-allow-origin") == origin


def test_rate_limit_headers_on_success(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(settings, "RATE_LIMIT_REQUESTS", 1000)
    response = client.get("/api/v1/auth/me")
    # 401 expected without token, but rate-limit headers should still be present
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers


def test_rate_limit_blocks_burst(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(settings, "RATE_LIMIT_AUTH_REQUESTS", 3)
    monkeypatch.setattr(settings, "RATE_LIMIT_AUTH_WINDOW_SECONDS", 60)

    # Use a unique path under auth with unique forwarded IP to avoid cross-test pollution
    headers = {"X-Forwarded-For": "203.0.113.99"}
    codes = []
    for _ in range(5):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@example.com", "password": "WrongPass1"},
            headers=headers,
        )
        codes.append(resp.status_code)
    assert 429 in codes
