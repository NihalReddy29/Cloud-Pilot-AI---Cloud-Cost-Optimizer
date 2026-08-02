"""OpenTelemetry tracer provider configuration."""

from __future__ import annotations

from typing import Any

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def setup_tracing() -> Any | None:
    """
    Configure OTLP HTTP trace exporter when ``OTEL_ENABLED`` is true.

    Returns the TracerProvider or None when disabled / unavailable.
    """
    if not settings.OTEL_ENABLED:
        logger.info("OpenTelemetry tracing disabled")
        return None

    try:
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.sdk.trace.sampling import ParentBasedTraceIdRatio
    except ImportError:
        logger.warning("OpenTelemetry packages not installed; tracing skipped")
        return None

    resource = Resource.create(
        {
            "service.name": settings.OTEL_SERVICE_NAME,
            "service.version": settings.APP_VERSION,
            "deployment.environment": settings.APP_ENV,
        }
    )
    sampler = ParentBasedTraceIdRatio(settings.OTEL_TRACES_SAMPLER_ARG)
    provider = TracerProvider(resource=resource, sampler=sampler)
    endpoint = settings.OTEL_EXPORTER_OTLP_ENDPOINT.rstrip("/")
    # Prefer /v1/traces path for OTLP/HTTP
    traces_endpoint = endpoint if endpoint.endswith("/v1/traces") else f"{endpoint}/v1/traces"
    exporter = OTLPSpanExporter(endpoint=traces_endpoint)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    logger.info(
        "OpenTelemetry tracing enabled",
        extra={"endpoint": traces_endpoint, "service": settings.OTEL_SERVICE_NAME},
    )
    return provider


def instrument_app(app: Any) -> None:
    """Attach FastAPI / ASGI instrumentation when OTEL is enabled."""
    if not settings.OTEL_ENABLED:
        return
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    except ImportError:
        logger.warning("opentelemetry-instrumentation-fastapi missing")
        return
    FastAPIInstrumentor.instrument_app(app, excluded_urls="metrics,health")
    logger.info("FastAPI instrumented for OpenTelemetry")
