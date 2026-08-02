"""
Celery application — Redis broker/backend, Beat schedule, task autodiscovery.

API processes only enqueue work via ``.delay()`` / ``.apply_async()``.
Workers execute jobs; Beat emits periodic schedules. Nothing blocks HTTP.
"""

from __future__ import annotations

from celery import Celery

from app.core.config import settings
from app.scheduler.beat_schedule import BEAT_SCHEDULE

celery_app = Celery(
    "cloudpilot",
    broker=settings.celery_broker,
    backend=settings.celery_backend,
    include=[
        "app.workers.tasks.health",
        "app.workers.tasks.metrics",
        "app.workers.tasks.ml",
        "app.workers.tasks.cache",
        "app.workers.tasks.reports",
        "app.workers.tasks.alerts",
        "app.workers.tasks.pipeline",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_default_retry_delay=30,
    task_annotations={
        "*": {
            "max_retries": settings.RETRY_MAX_ATTEMPTS,
            "autoretry_for": (ConnectionError, TimeoutError, OSError),
            "retry_backoff": True,
            "retry_backoff_max": int(settings.RETRY_MAX_DELAY_SECONDS * 10),
            "retry_jitter": True,
        }
    },
    worker_prefetch_multiplier=1,
    result_expires=86400,
    broker_connection_retry_on_startup=True,
    broker_transport_options={
        "visibility_timeout": 3600,
        "retry_policy": {"timeout": 5.0},
    },
    beat_schedule=BEAT_SCHEDULE,
    task_default_queue="cloudpilot",
    task_routes={
        "cloudpilot.collect_cloud_metrics": {"queue": "cloudpilot"},
        "cloudpilot.run_ml_models": {"queue": "cloudpilot"},
        "cloudpilot.refresh_cache": {"queue": "cloudpilot"},
        "cloudpilot.generate_reports": {"queue": "cloudpilot"},
        "cloudpilot.run_scheduled_reports": {"queue": "cloudpilot"},
        "cloudpilot.generate_alerts": {"queue": "cloudpilot"},
        "cloudpilot.hourly_pipeline": {"queue": "cloudpilot"},
    },
    task_soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
)


@celery_app.on_after_configure.connect
def _log_schedule(sender, **_kwargs) -> None:  # type: ignore[no-untyped-def]
    from app.core.logging import get_logger

    get_logger(__name__).info(
        "Celery configured",
        extra={
            "broker": settings.celery_broker,
            "backend": settings.celery_backend,
            "beat_entries": list(BEAT_SCHEDULE.keys()),
        },
    )


# Register task modules on import so API / Beat / Worker share the same registry.
from app.workers.tasks import (  # noqa: E402, F401
    alerts,
    cache,
    health,
    metrics,
    ml,
    pipeline,
    reports,
)
