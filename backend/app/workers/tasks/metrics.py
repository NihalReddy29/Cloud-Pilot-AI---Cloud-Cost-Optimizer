"""Celery task: collect cloud metrics."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.config import settings
from app.core.logging import get_logger
from app.services.metrics_collection_service import MetricsCollectionService
from app.workers.celery_app import celery_app
from app.workers.task_utils import task_session

logger = get_logger(__name__)


@celery_app.task(
    name="cloudpilot.collect_cloud_metrics",
    soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    time_limit=settings.CELERY_TASK_TIME_LIMIT,
    acks_late=True,
)
def collect_cloud_metrics(organization_id: str | None = None) -> dict[str, Any]:
    """Background job — pull metrics and persist to PostgreSQL."""
    org_uuid = UUID(organization_id) if organization_id else None
    with task_session() as db:
        result = MetricsCollectionService(db).collect(org_uuid)
    logger.info("Task collect_cloud_metrics finished", extra=result)
    return result
