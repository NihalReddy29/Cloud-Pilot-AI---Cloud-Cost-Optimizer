"""FinOps report service — list/get/create with generation hooks."""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.pagination import Page, PaginationParams, SortParams, apply_sorting, paginate
from app.core.exceptions import NotFoundError
from app.models.enums import ReportStatus, ReportType
from app.models.report import Report
from app.services.report_generation_service import ReportGenerationService


class ReportService:
    """Create and list FinOps reports."""

    SORTABLE = {
        "created_at": Report.created_at,
        "updated_at": Report.updated_at,
        "title": Report.title,
        "report_type": Report.report_type,
        "status": Report.status,
        "period_start": Report.period_start,
        "period_end": Report.period_end,
    }

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_reports(
        self,
        organization_id: UUID,
        *,
        pagination: PaginationParams,
        sort: SortParams,
        report_type: ReportType | None = None,
        status: ReportStatus | None = None,
    ) -> Page[dict[str, Any]]:
        stmt = select(Report).where(Report.organization_id == organization_id)
        if report_type is not None:
            stmt = stmt.where(Report.report_type == report_type)
        if status is not None:
            stmt = stmt.where(Report.status == status)
        stmt = apply_sorting(stmt, Report, sort, allowed=self.SORTABLE)
        rows, total = paginate(self._db, stmt, pagination)
        return Page.from_parts(
            [self._serialize(r) for r in rows],
            total=total,
            pagination=pagination,
        )

    def get_report(self, organization_id: UUID, report_id: UUID) -> dict[str, Any]:
        row = self._db.scalar(
            select(Report).where(
                Report.id == report_id,
                Report.organization_id == organization_id,
            )
        )
        if row is None:
            raise NotFoundError(f"Report not found: {report_id}")
        return self._serialize(row)

    def create_report(
        self,
        organization_id: UUID,
        *,
        report_type: ReportType,
        title: str,
        generated_by: UUID | None = None,
        period_start: date | None = None,
        period_end: date | None = None,
        summary: dict[str, Any] | None = None,
        formats: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Create a report.

        When ``formats`` is provided (or summary is omitted), generate live content
        and write PDF/CSV artifacts. Passing an explicit ``summary`` without formats
        keeps the lightweight inline create path.
        """
        if formats or summary is None:
            return ReportGenerationService(self._db).generate_report(
                organization_id,
                report_type=report_type,
                title=title,
                generated_by=generated_by,
                period_start=period_start,
                period_end=period_end,
                formats=formats or ["pdf", "csv"],
                source="api",
            )

        # Legacy / test path: store caller-provided summary only
        row = Report(
            organization_id=organization_id,
            generated_by=generated_by,
            report_type=report_type,
            status=ReportStatus.READY,
            title=title,
            period_start=period_start,
            period_end=period_end,
            storage_uri=None,
            summary=summary,
        )
        self._db.add(row)
        self._db.flush()
        return self._serialize(row)

    @staticmethod
    def _serialize(row: Report) -> dict[str, Any]:
        artifacts = (row.summary or {}).get("artifacts") or {}
        return {
            "id": str(row.id),
            "organization_id": str(row.organization_id),
            "generated_by": str(row.generated_by) if row.generated_by else None,
            "report_type": row.report_type.value
            if hasattr(row.report_type, "value")
            else str(row.report_type),
            "status": row.status.value if hasattr(row.status, "value") else str(row.status),
            "title": row.title,
            "period_start": row.period_start.isoformat() if row.period_start else None,
            "period_end": row.period_end.isoformat() if row.period_end else None,
            "storage_uri": row.storage_uri,
            "error_message": row.error_message,
            "summary": row.summary or {},
            "formats": list(artifacts.keys()) or (row.summary or {}).get("formats") or [],
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
