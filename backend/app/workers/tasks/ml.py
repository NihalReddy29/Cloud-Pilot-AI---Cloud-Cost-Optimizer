"""Celery task: run ML inference."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.config import settings
from app.core.logging import get_logger
from app.services.ml_inference_service import MLInferenceService
from app.workers.celery_app import celery_app
from app.workers.task_utils import task_session

logger = get_logger(__name__)


@celery_app.task(
    name="cloudpilot.run_ml_models",
    soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    time_limit=settings.CELERY_TASK_TIME_LIMIT,
    acks_late=True,
)
def run_ml_models(organization_id: str | None = None) -> dict[str, Any]:
    """Background job — forecasting / recommendations inference."""
    org_uuid = UUID(organization_id) if organization_id else None
    with task_session() as db:
        result = MLInferenceService(db).run(org_uuid)
    logger.info("Task run_ml_models finished", extra=result)
    return result
