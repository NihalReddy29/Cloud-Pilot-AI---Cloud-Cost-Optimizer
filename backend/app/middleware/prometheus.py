"""Prometheus HTTP metrics middleware (FastAPI-safe)."""

from __future__ import annotations

import time
from collections.abc import Callable

from prometheus_client import Counter, Gauge, Histogram
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)
INPROGRESS = Gauge(
    "cloudpilot_http_requests_inprogress",
    "In-progress HTTP requests",
    ["method"],
)


def _route_label(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    if isinstance(path, str) and path:
        return path
    return request.url.path


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Record request count, latency, and in-progress gauges."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in {"/metrics", "/favicon.ico"}:
            return await call_next(request)

        method = request.method
        INPROGRESS.labels(method=method).inc()
        started = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration = time.perf_counter() - started
            path = _route_label(request)
            status_class = f"{status_code // 100}xx"
            REQUESTS.labels(method=method, path=path, status=status_class).inc()
            REQUEST_DURATION.labels(method=method, path=path).observe(duration)
            INPROGRESS.labels(method=method).dec()
