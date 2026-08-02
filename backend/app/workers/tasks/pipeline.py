"""
Hourly FinOps pipeline — ordered chain of background jobs.

Runs inside a worker process. The API only enqueues this task (or Beat does).
"""

from __future__ import annotations

from typing import Any

from celery import chain

from app.core.config import settings
from app.core.logging import get_logger
from app.workers.celery_app import celery_app
from app.workers.tasks.alerts import generate_alerts
from app.workers.tasks.cache import refresh_cache
from app.workers.tasks.metrics import collect_cloud_metrics
from app.workers.tasks.ml import run_ml_models
from app.workers.tasks.reports import generate_reports

logger = get_logger(__name__)


@celery_app.task(
    name="cloudpilot.hourly_pipeline",
    soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT * 5,
    time_limit=settings.CELERY_TASK_TIME_LIMIT * 5,
    acks_late=True,
)
def hourly_pipeline(organization_id: str | None = None) -> dict[str, Any]:
    """
    Enqueue the ordered FinOps chain without executing it inline.

    Order:
      collect metrics → run ML → refresh cache → generate alerts → generate reports

    Returns the Celery AsyncResult id of the chain so callers can poll status.
    """
    workflow = chain(
        collect_cloud_metrics.s(organization_id),
        run_ml_models.si(organization_id),
        refresh_cache.si(organization_id),
        generate_alerts.si(organization_id),
        generate_reports.si(organization_id),
    )
    async_result = workflow.apply_async()
    logger.info(
        "Hourly pipeline enqueued",
        extra={"chain_id": async_result.id, "organization_id": organization_id},
    )
    return {
        "status": "enqueued",
        "chain_id": async_result.id,
        "organization_id": organization_id,
        "steps": [
            "collect_cloud_metrics",
            "run_ml_models",
            "refresh_cache",
            "generate_alerts",
            "generate_reports",
        ],
    }


@celery_app.task(
    name="cloudpilot.hourly_pipeline_sync",
    soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT * 5,
    time_limit=settings.CELERY_TASK_TIME_LIMIT * 5,
    acks_late=True,
)
def hourly_pipeline_sync(organization_id: str | None = None) -> dict[str, Any]:
    """
    Execute all pipeline steps sequentially in one worker process.

    Useful for tests and local debugging. Production Beat uses
    ``hourly_pipeline`` (async chain) by default.
    """
    metrics = collect_cloud_metrics(organization_id)
    ml = run_ml_models(organization_id)
    cache = refresh_cache(organization_id)
    alerts = generate_alerts(organization_id)
    reports = generate_reports(organization_id)
    return {
        "status": "completed",
        "metrics": metrics,
        "ml": ml,
        "cache": cache,
        "alerts": alerts,
        "reports": reports,
    }
