"""Celery task: refresh Redis caches."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.config import settings
from app.core.logging import get_logger
from app.services.cache_refresh_service import CacheRefreshService
from app.workers.celery_app import celery_app
from app.workers.task_utils import task_session

logger = get_logger(__name__)


@celery_app.task(
    name="cloudpilot.refresh_cache",
    soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    time_limit=settings.CELERY_TASK_TIME_LIMIT,
    acks_late=True,
)
def refresh_cache(organization_id: str | None = None) -> dict[str, Any]:
    """Background job — invalidate and warm dashboard/forecast caches."""
    org_uuid = UUID(organization_id) if organization_id else None
    with task_session() as db:
        result = CacheRefreshService(db).refresh(org_uuid)
    logger.info("Task refresh_cache finished", extra=result)
    return result
