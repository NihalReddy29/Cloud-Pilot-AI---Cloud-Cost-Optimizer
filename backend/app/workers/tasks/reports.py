"""Celery tasks: generate reports and run schedules."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.config import settings
from app.core.logging import get_logger
from app.services.report_generation_service import ReportGenerationService
from app.workers.celery_app import celery_app
from app.workers.task_utils import task_session

logger = get_logger(__name__)


@celery_app.task(
    name="cloudpilot.generate_reports",
    soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    time_limit=settings.CELERY_TASK_TIME_LIMIT,
    acks_late=True,
)
def generate_reports(organization_id: str | None = None) -> dict[str, Any]:
    """Background job — create monthly, forecast, and recommendation reports."""
    org_uuid = UUID(organization_id) if organization_id else None
    with task_session() as db:
        result = ReportGenerationService(db).generate(org_uuid)
    logger.info("Task generate_reports finished", extra=result)
    return result


@celery_app.task(
    name="cloudpilot.run_scheduled_reports",
    soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    time_limit=settings.CELERY_TASK_TIME_LIMIT,
    acks_late=True,
)
def run_scheduled_reports(organization_id: str | None = None) -> dict[str, Any]:
    """Evaluate Redis report schedules and generate due reports."""
    org_uuid = UUID(organization_id) if organization_id else None
    with task_session() as db:
        result = ReportGenerationService(db).run_due_schedules(org_uuid)
    logger.info("Task run_scheduled_reports finished", extra=result)
    return result
