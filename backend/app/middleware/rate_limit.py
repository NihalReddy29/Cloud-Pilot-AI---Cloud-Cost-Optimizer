"""Redis-backed (or in-memory) fixed-window rate limiting."""

from __future__ import annotations

import time
from collections.abc import Callable
from threading import Lock

from jose import JWTError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.core.logging import get_logger
from app.core.security import decode_access_token

logger = get_logger(__name__)

_AUTH_PREFIXES = (
    f"{settings.API_V1_PREFIX}/auth/login",
    f"{settings.API_V1_PREFIX}/auth/register",
    f"{settings.API_V1_PREFIX}/auth/refresh",
)


def _is_exempt(path: str) -> bool:
    if path in {"/", "/docs", "/redoc", "/openapi.json", settings.METRICS_PATH}:
        return True
    if path.startswith("/docs") or path.startswith("/redoc"):
        return True
    health_root = f"{settings.API_V1_PREFIX}/health"
    return path == health_root or path.startswith(f"{health_root}/")


class _MemoryWindow:
    """Process-local fixed window counter (tests / Redis outage fallback)."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._windows: dict[str, tuple[int, int]] = {}

    def hit(self, key: str, limit: int, window: int) -> tuple[bool, int, int]:
        now = int(time.time())
        bucket = now // window
        with self._lock:
            count, stored_bucket = self._windows.get(key, (0, -1))
            if stored_bucket != bucket:
                count = 0
                stored_bucket = bucket
            count += 1
            self._windows[key] = (count, stored_bucket)
            remaining = max(0, limit - count)
            reset_at = (bucket + 1) * window
            return count <= limit, remaining, reset_at


_memory = _MemoryWindow()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Enforce per-client request quotas; attach rate-limit response headers."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if not settings.RATE_LIMIT_ENABLED or request.method == "OPTIONS":
            return await call_next(request)

        path = request.url.path.rstrip("/") or "/"
        # Normalize trailing slash removal for health checks that may include it
        if _is_exempt(path) or _is_exempt(request.url.path):
            return await call_next(request)

        limit, window = self._limits_for(path)
        client_key = self._client_key(request)
        allowed, remaining, reset_at = self._consume(client_key, limit, window)

        if not allowed:
            retry_after = max(1, reset_at - int(time.time()))
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Rate limit exceeded",
                    "code": "rate_limit_exceeded",
                    "details": {"limit": limit, "window_seconds": window},
                    "request_id": request.headers.get("X-Request-ID"),
                },
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_at),
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_at)
        return response

    def _limits_for(self, path: str) -> tuple[int, int]:
        if any(path.startswith(p) for p in _AUTH_PREFIXES):
            return settings.RATE_LIMIT_AUTH_REQUESTS, settings.RATE_LIMIT_AUTH_WINDOW_SECONDS
        return settings.RATE_LIMIT_REQUESTS, settings.RATE_LIMIT_WINDOW_SECONDS

    def _client_key(self, request: Request) -> str:
        user_id = getattr(request.state, "user_id", None)
        if user_id:
            return f"user:{user_id}"

        auth = request.headers.get("Authorization")
        if auth and auth.lower().startswith("bearer "):
            token = auth.split(" ", 1)[1].strip()
            try:
                sub = decode_access_token(token).get("sub")
                if sub:
                    return f"user:{sub}"
            except JWTError:
                pass

        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            ip = forwarded.split(",")[0].strip()
        else:
            ip = request.client.host if request.client else "unknown"
        return f"ip:{ip}"

    def _consume(self, client_key: str, limit: int, window: int) -> tuple[bool, int, int]:
        redis_key = f"ratelimit:{client_key}:{window}"
        try:
            from app.cache.redis_client import get_cache_redis

            client = get_cache_redis()
            count = int(client.incr(redis_key))
            if count == 1:
                client.expire(redis_key, window)
            ttl = int(client.ttl(redis_key))
            reset_at = int(time.time()) + (ttl if ttl > 0 else window)
            remaining = max(0, limit - count)
            return count <= limit, remaining, reset_at
        except Exception as exc:  # noqa: BLE001 — degrade gracefully
            logger.debug("Rate limit Redis unavailable; using memory", extra={"error": str(exc)})
            return _memory.hit(f"{client_key}:{window}", limit, window)
