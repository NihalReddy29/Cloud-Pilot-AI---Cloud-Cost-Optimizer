"""Structured logging with optional JSON output and trace correlation."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

from app.core.config import settings


class JsonFormatter(logging.Formatter):
    """Emit one JSON object per log line for collectors (Loki / OTel / CloudWatch)."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": settings.OTEL_SERVICE_NAME,
            "environment": settings.APP_ENV,
            "version": settings.APP_VERSION,
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        for key in (
            "request_id",
            "trace_id",
            "span_id",
            "path",
            "method",
            "status_code",
            "duration_ms",
            "client_ip",
        ):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value

        # Merge standard `extra=` keys that are not reserved LogRecord attrs
        reserved = set(logging.makeLogRecord({}).__dict__.keys()) | {
            "message",
            "asctime",
        }
        for key, value in record.__dict__.items():
            if key not in reserved and key not in payload and not key.startswith("_"):
                try:
                    json.dumps(value)
                    payload[key] = value
                except TypeError:
                    payload[key] = str(value)

        return json.dumps(payload, default=str)


class TraceContextFilter(logging.Filter):
    """Attach OpenTelemetry trace/span IDs to log records when available."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            from opentelemetry import trace

            span = trace.get_current_span()
            ctx = span.get_span_context()
            if ctx and ctx.is_valid:
                record.trace_id = format(ctx.trace_id, "032x")  # type: ignore[attr-defined]
                record.span_id = format(ctx.span_id, "016x")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 — logging must never break the app
            pass
        return True


def configure_logging() -> None:
    """Configure root logger for text or JSON console output."""
    level = logging.DEBUG if settings.APP_DEBUG else logging.INFO
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level)

    handler = logging.StreamHandler(sys.stdout)
    handler.addFilter(TraceContextFilter())
    if settings.LOG_FORMAT == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%dT%H:%M:%S",
            )
        )
    root.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger."""
    return logging.getLogger(name)
