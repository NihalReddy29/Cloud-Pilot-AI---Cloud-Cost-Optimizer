"""Baseline HTTP security headers."""

from __future__ import annotations

from collections.abc import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach secure-by-default response headers."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        if not settings.SECURITY_HEADERS_ENABLED:
            return response

        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=()",
        )
        response.headers.setdefault("X-XSS-Protection", "0")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        if settings.SECURITY_CSP:
            response.headers.setdefault("Content-Security-Policy", settings.SECURITY_CSP)

        if settings.SECURITY_HSTS_ENABLED or settings.APP_ENV == "production":
            response.headers.setdefault(
                "Strict-Transport-Security",
                f"max-age={settings.SECURITY_HSTS_MAX_AGE}; includeSubDomains",
            )

        # Avoid caching authenticated API responses by default
        if (
            request.url.path.startswith(settings.API_V1_PREFIX)
            and "Cache-Control" not in response.headers
        ):
            if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
                response.headers["Cache-Control"] = "no-store"
            elif request.url.path.rstrip("/").endswith(("/health", "/live", "/ready")):
                response.headers["Cache-Control"] = (
                    f"public, max-age={settings.HTTP_CACHE_HEALTH_MAX_AGE}"
                )
            elif request.headers.get("Authorization"):
                response.headers["Cache-Control"] = "private, no-store"

        return response
