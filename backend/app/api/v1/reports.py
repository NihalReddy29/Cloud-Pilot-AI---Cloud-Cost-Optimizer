"""Reports REST API — generate, download, schedule FinOps reports."""

from __future__ import annotations

from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.pagination import Page, PaginationParams, SortParams, pagination_deps, sort_deps
from app.core.exceptions import ValidationAppError
from app.database.session import get_db
from app.dependencies.auth import CurrentUser
from app.models.enums import ReportStatus, ReportType
from app.services.report_generation_service import ReportGenerationService
from app.services.report_schedule_service import ReportScheduleService
from app.services.report_service import ReportService
from app.workers.celery_app import celery_app
from app.workers.tasks.reports import generate_reports, run_scheduled_reports

router = APIRouter()


class CreateReportRequest(BaseModel):
    report_type: ReportType = Field(
        ...,
        description="cost_summary (monthly) | forecast | recommendations | anomalies | executive",
    )
    title: str = Field(..., min_length=1, max_length=255)
    period_start: date | None = None
    period_end: date | None = None
    summary: dict | None = None
    formats: list[Literal["pdf", "csv"]] | None = Field(
        default=None,
        description="When set (or summary omitted), generate live PDF/CSV artifacts",
    )


class GenerateReportRequest(BaseModel):
    report_type: ReportType = Field(
        ...,
        description="cost_summary=monthly | forecast | recommendations | anomalies | executive",
    )
    title: str | None = Field(default=None, max_length=255)
    period_start: date | None = None
    period_end: date | None = None
    formats: list[Literal["pdf", "csv"]] = Field(default_factory=lambda: ["pdf", "csv"])


class CreateScheduleRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    report_type: ReportType
    formats: list[Literal["pdf", "csv"]] = Field(default_factory=lambda: ["pdf", "csv"])
    cadence: Literal["daily", "weekly", "monthly"] = "monthly"
    day_of_month: int = Field(default=1, ge=1, le=28)
    enabled: bool = True


@router.get(
    "",
    response_model=Page[dict],
    summary="List reports",
)
def list_reports(
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(pagination_deps),
    sort: SortParams = Depends(sort_deps),
    report_type: ReportType | None = Query(None),
    status_filter: ReportStatus | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
) -> Page[dict]:
    return ReportService(db).list_reports(
        current_user.organization_id,
        pagination=pagination,
        sort=sort,
        report_type=report_type,
        status=status_filter,
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Create report",
)
def create_report(
    body: CreateReportRequest,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return ReportService(db).create_report(
        current_user.organization_id,
        report_type=body.report_type,
        title=body.title,
        generated_by=current_user.id,
        period_start=body.period_start,
        period_end=body.period_end,
        summary=body.summary,
        formats=list(body.formats) if body.formats is not None else None,
    )


@router.post(
    "/generate",
    status_code=status.HTTP_201_CREATED,
    summary="Generate typed report with PDF/CSV",
)
def generate_report(
    body: GenerateReportRequest,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    labels = {
        ReportType.COST_SUMMARY: "Monthly cost summary",
        ReportType.FORECAST: "Forecast report",
        ReportType.RECOMMENDATIONS: "Recommendation report",
        ReportType.ANOMALIES: "Anomaly report",
        ReportType.EXECUTIVE: "Executive report",
    }
    title = body.title or f"{labels.get(body.report_type, 'Report')} — {date.today().isoformat()}"
    return ReportGenerationService(db).generate_report(
        current_user.organization_id,
        report_type=body.report_type,
        title=title,
        generated_by=current_user.id,
        period_start=body.period_start,
        period_end=body.period_end,
        formats=list(body.formats),
        source="api_generate",
    )


@router.get(
    "/schedule",
    summary="List report schedules",
)
def list_report_schedules(current_user: CurrentUser) -> dict[str, object]:
    items = ReportScheduleService().list_schedules(current_user.organization_id)
    beat = celery_app.conf.beat_schedule or {}
    system = {
        name: {
            "task": entry.get("task"),
            "schedule": str(entry.get("schedule")),
        }
        for name, entry in beat.items()
        if "report" in name or "pipeline" in name
    }
    return {"schedules": items, "system_jobs": system}


@router.post(
    "/schedule",
    status_code=status.HTTP_201_CREATED,
    summary="Create report schedule",
)
def create_report_schedule(
    body: CreateScheduleRequest,
    current_user: CurrentUser,
) -> dict[str, object]:
    return ReportScheduleService().create_schedule(
        current_user.organization_id,
        name=body.name,
        report_type=body.report_type,
        formats=list(body.formats),
        cadence=body.cadence,
        day_of_month=body.day_of_month,
        enabled=body.enabled,
    )


@router.delete(
    "/schedule/{schedule_id}",
    summary="Delete report schedule",
)
def delete_report_schedule(
    schedule_id: str,
    current_user: CurrentUser,
) -> dict[str, object]:
    return ReportScheduleService().delete_schedule(current_user.organization_id, schedule_id)


@router.post(
    "/schedule/run",
    summary="Run due schedules now",
    description="Enqueue Celery job to evaluate and run due report schedules for this org.",
)
def run_schedules_now(current_user: CurrentUser) -> dict[str, object]:
    async_result = run_scheduled_reports.delay(str(current_user.organization_id))
    return {
        "task_id": async_result.id,
        "task_name": "cloudpilot.run_scheduled_reports",
        "status": "queued",
    }


@router.post(
    "/jobs/generate",
    summary="Enqueue batch report generation",
)
def enqueue_batch_generate(current_user: CurrentUser) -> dict[str, object]:
    async_result = generate_reports.delay(str(current_user.organization_id))
    return {
        "task_id": async_result.id,
        "task_name": "cloudpilot.generate_reports",
        "status": "queued",
    }


@router.get(
    "/{report_id}/download",
    summary="Download report PDF or CSV",
)
def download_report(
    report_id: UUID,
    current_user: CurrentUser,
    format: Literal["pdf", "csv"] = Query("pdf", alias="format"),
    db: Session = Depends(get_db),
) -> FileResponse:
    if format not in {"pdf", "csv"}:
        raise ValidationAppError("format must be pdf or csv")
    path = ReportGenerationService(db).download_path(
        current_user.organization_id,
        report_id,
        fmt=format,
    )
    media = "application/pdf" if format == "pdf" else "text/csv"
    return FileResponse(
        path,
        media_type=media,
        filename=path.name,
    )


@router.get(
    "/{report_id}",
    summary="Get report",
)
def get_report(
    report_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return ReportService(db).get_report(current_user.organization_id, report_id)
