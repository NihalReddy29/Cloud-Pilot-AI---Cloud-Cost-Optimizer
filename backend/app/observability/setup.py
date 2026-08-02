"""Wire Prometheus metrics and OpenTelemetry into the FastAPI app."""

from __future__ import annotations

from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.core.config import settings
from app.core.logging import get_logger
from app.middleware.prometheus import PrometheusMiddleware
from app.observability.tracing import instrument_app, setup_tracing

logger = get_logger(__name__)


def setup_observability(app: FastAPI) -> None:
    """
    Enable metrics scrape endpoint and optional distributed tracing.

    Safe to call multiple times; no-ops when features are disabled.
    """
    setup_tracing()
    instrument_app(app)
    _setup_prometheus(app)


def _setup_prometheus(app: FastAPI) -> None:
    if not settings.METRICS_ENABLED:
        logger.info("Prometheus metrics disabled")
        return

    app.add_middleware(PrometheusMiddleware)

    @app.get(settings.METRICS_PATH, tags=["Observability"], include_in_schema=True)
    async def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    logger.info("Prometheus metrics exposed", extra={"path": settings.METRICS_PATH})
