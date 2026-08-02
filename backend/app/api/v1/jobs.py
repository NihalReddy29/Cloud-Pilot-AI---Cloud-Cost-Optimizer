"""
Jobs API — enqueue Celery work without blocking the request.

Every endpoint returns a task id immediately after publishing to Redis.
"""

from __future__ import annotations

from typing import Any

from celery.result import AsyncResult
from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.dependencies.auth import AdminUser
from app.workers.celery_app import celery_app
from app.workers.tasks.alerts import generate_alerts
from app.workers.tasks.cache import refresh_cache
from app.workers.tasks.metrics import collect_cloud_metrics
from app.workers.tasks.ml import run_ml_models
from app.workers.tasks.pipeline import hourly_pipeline, hourly_pipeline_sync
from app.workers.tasks.reports import generate_reports

router = APIRouter()


class EnqueueResponse(BaseModel):
    task_id: str
    task_name: str
    status: str = "queued"


class JobTriggerRequest(BaseModel):
    organization_id: str | None = Field(
        default=None,
        description="Optional org scope; omit to run for all active organizations",
    )


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    result: Any | None = None


def _enqueue(task, name: str, organization_id: str | None) -> EnqueueResponse:
    async_result = task.delay(organization_id)
    return EnqueueResponse(task_id=async_result.id, task_name=name, status="queued")


@router.get("/schedule")
def get_schedule(admin: AdminUser) -> dict[str, Any]:
    """Inspect Beat schedule (admin)."""
    _ = admin
    schedule = celery_app.conf.beat_schedule or {}
    return {
        "broker": celery_app.conf.broker_url,
        "backend": celery_app.conf.result_backend,
        "entries": {
            name: {
                "task": entry.get("task"),
                "schedule": str(entry.get("schedule")),
            }
            for name, entry in schedule.items()
        },
    }


@router.get("/tasks/{task_id}", response_model=TaskStatusResponse)
def get_task_status(task_id: str, admin: AdminUser) -> TaskStatusResponse:
    """Poll Celery task state (admin)."""
    _ = admin
    result = AsyncResult(task_id, app=celery_app)
    payload: Any | None
    if result.successful():
        payload = result.result
    elif result.failed():
        payload = str(result.result)
    else:
        payload = None
    return TaskStatusResponse(task_id=task_id, status=result.status, result=payload)


@router.post("/collect-metrics", response_model=EnqueueResponse)
def enqueue_collect_metrics(
    admin: AdminUser,
    payload: JobTriggerRequest | None = None,
) -> EnqueueResponse:
    """Enqueue metrics collection (non-blocking)."""
    _ = admin
    org_id = payload.organization_id if payload else None
    return _enqueue(collect_cloud_metrics, "cloudpilot.collect_cloud_metrics", org_id)


@router.post("/run-ml", response_model=EnqueueResponse)
def enqueue_run_ml(
    admin: AdminUser,
    payload: JobTriggerRequest | None = None,
) -> EnqueueResponse:
    """Enqueue ML inference (non-blocking)."""
    _ = admin
    org_id = payload.organization_id if payload else None
    return _enqueue(run_ml_models, "cloudpilot.run_ml_models", org_id)


@router.post("/refresh-cache", response_model=EnqueueResponse)
def enqueue_refresh_cache(
    admin: AdminUser,
    payload: JobTriggerRequest | None = None,
) -> EnqueueResponse:
    """Enqueue cache refresh (non-blocking)."""
    _ = admin
    org_id = payload.organization_id if payload else None
    return _enqueue(refresh_cache, "cloudpilot.refresh_cache", org_id)


@router.post("/generate-reports", response_model=EnqueueResponse)
def enqueue_generate_reports(
    admin: AdminUser,
    payload: JobTriggerRequest | None = None,
) -> EnqueueResponse:
    """Enqueue report generation (non-blocking)."""
    _ = admin
    org_id = payload.organization_id if payload else None
    return _enqueue(generate_reports, "cloudpilot.generate_reports", org_id)


@router.post("/generate-alerts", response_model=EnqueueResponse)
def enqueue_generate_alerts(
    admin: AdminUser,
    payload: JobTriggerRequest | None = None,
) -> EnqueueResponse:
    """Enqueue alert generation (non-blocking)."""
    _ = admin
    org_id = payload.organization_id if payload else None
    return _enqueue(generate_alerts, "cloudpilot.generate_alerts", org_id)


@router.post("/pipeline", response_model=EnqueueResponse)
def enqueue_pipeline(
    admin: AdminUser,
    payload: JobTriggerRequest | None = None,
) -> EnqueueResponse:
    """Enqueue the full hourly pipeline chain (non-blocking)."""
    _ = admin
    org_id = payload.organization_id if payload else None
    return _enqueue(hourly_pipeline, "cloudpilot.hourly_pipeline", org_id)


@router.post("/pipeline/sync", response_model=EnqueueResponse)
def enqueue_pipeline_sync(
    admin: AdminUser,
    payload: JobTriggerRequest | None = None,
) -> EnqueueResponse:
    """Enqueue synchronous in-worker pipeline (still non-blocking for the API)."""
    _ = admin
    org_id = payload.organization_id if payload else None
    return _enqueue(hourly_pipeline_sync, "cloudpilot.hourly_pipeline_sync", org_id)
