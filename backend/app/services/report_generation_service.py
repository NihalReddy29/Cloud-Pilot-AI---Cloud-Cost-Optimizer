"""FinOps report generation — typed summaries, PDF/CSV artifacts, batch jobs."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import NotFoundError, ValidationAppError
from app.core.logging import get_logger
from app.models.enums import ReportStatus, ReportType
from app.models.organization import Organization
from app.models.report import Report
from app.observability.metrics import REPORTS_GENERATED
from app.services.report_content_builder import ReportContentBuilder
from app.services.report_export import write_csv_report, write_pdf_report
from app.services.report_schedule_service import ReportScheduleService

logger = get_logger(__name__)


class ReportGenerationService:
    """Create FinOps reports with optional PDF/CSV exports."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._builder = ReportContentBuilder(db)

    def generate(self, organization_id: UUID | None = None) -> dict[str, Any]:
        """Hourly/scheduled batch: monthly + forecast + recommendations for each org."""
        orgs = self._organizations(organization_id)
        created = 0
        today = date.today()
        period_start = today.replace(day=1)

        for org in orgs:
            for report_type, title in (
                (ReportType.COST_SUMMARY, f"Monthly cost summary — {today.isoformat()}"),
                (ReportType.FORECAST, f"Forecast report — {today.isoformat()}"),
                (ReportType.RECOMMENDATIONS, f"Recommendation report — {today.isoformat()}"),
            ):
                self.generate_report(
                    org.id,
                    report_type=report_type,
                    title=title,
                    period_start=period_start,
                    period_end=today,
                    formats=["pdf", "csv"],
                    source="report_job",
                )
                created += 1

        logger.info("Reports generated", extra={"reports_created": created})
        return {"reports_created": created, "organizations": len(orgs)}

    def run_due_schedules(self, organization_id: UUID | None = None) -> dict[str, Any]:
        """Execute Redis-backed report schedules that are due today."""
        orgs = self._organizations(organization_id)
        scheduler = ReportScheduleService()
        ran = 0
        for org in orgs:
            for item in scheduler.due_schedules(org.id):
                try:
                    report_type = ReportType(item["report_type"])
                except ValueError:
                    continue
                today = date.today()
                period_start = (
                    today.replace(day=1)
                    if item.get("cadence") == "monthly"
                    else today - timedelta(days=30)
                )
                self.generate_report(
                    org.id,
                    report_type=report_type,
                    title=f"{item.get('name')} — {today.isoformat()}",
                    period_start=period_start,
                    period_end=today,
                    formats=list(item.get("formats") or ["pdf", "csv"]),
                    source="report_schedule",
                )
                scheduler.mark_run(org.id, str(item["id"]))
                ran += 1
        return {"schedules_run": ran, "organizations": len(orgs)}

    def generate_report(
        self,
        organization_id: UUID,
        *,
        report_type: ReportType,
        title: str,
        generated_by: UUID | None = None,
        period_start: date | None = None,
        period_end: date | None = None,
        formats: list[str] | None = None,
        source: str = "api",
    ) -> dict[str, Any]:
        if period_start and period_end and period_end < period_start:
            raise ValidationAppError("period_end must be on or after period_start")

        fmt = [f.lower() for f in (formats or ["pdf", "csv"])]
        for item in fmt:
            if item not in {"pdf", "csv"}:
                raise ValidationAppError(f"Unsupported format '{item}'. Use pdf and/or csv.")

        summary = self._builder.build(
            organization_id,
            report_type,
            period_start=period_start,
            period_end=period_end,
        )
        summary["generated_at"] = datetime.now(UTC).isoformat()
        summary["source"] = source

        row = Report(
            organization_id=organization_id,
            generated_by=generated_by,
            report_type=report_type,
            status=ReportStatus.PENDING,
            title=title,
            period_start=period_start,
            period_end=period_end,
            storage_uri=None,
            summary=summary,
        )
        self._db.add(row)
        self._db.flush()

        try:
            artifacts = self._write_artifacts(row, formats=fmt)
            row.storage_uri = artifacts.get("pdf") or artifacts.get("csv")
            row.summary = {
                **summary,
                "artifacts": artifacts,
                "formats": fmt,
            }
            row.status = ReportStatus.READY
            row.error_message = None
            REPORTS_GENERATED.labels(
                report_type=row.report_type.value
                if hasattr(row.report_type, "value")
                else str(row.report_type),
                status="ready",
            ).inc()
        except Exception as exc:  # noqa: BLE001
            logger.exception("Report artifact generation failed", extra={"report_id": str(row.id)})
            row.status = ReportStatus.FAILED
            row.error_message = str(exc)
            row.summary = {**summary, "formats": fmt, "artifacts": {}}
            REPORTS_GENERATED.labels(
                report_type=row.report_type.value
                if hasattr(row.report_type, "value")
                else str(row.report_type),
                status="failed",
            ).inc()

        self._db.flush()
        return self._serialize(row)

    def download_path(
        self,
        organization_id: UUID,
        report_id: UUID,
        *,
        fmt: str,
    ) -> Path:
        row = self._db.scalar(
            select(Report).where(
                Report.id == report_id,
                Report.organization_id == organization_id,
            )
        )
        if row is None:
            raise NotFoundError(f"Report not found: {report_id}")
        artifacts = (row.summary or {}).get("artifacts") or {}
        key = fmt.lower()
        rel = artifacts.get(key)
        if not rel:
            # Fall back to regenerating missing artifact
            rebuilt = self._write_artifacts(row, formats=[key])
            row.summary = {**(row.summary or {}), "artifacts": {**artifacts, **rebuilt}}
            if not row.storage_uri:
                row.storage_uri = rebuilt.get(key)
            self._db.flush()
            rel = rebuilt.get(key)
        if not rel:
            raise NotFoundError(f"Report {fmt} artifact not found")
        path = Path(rel)
        if not path.is_file():
            raise NotFoundError(f"Report file missing on disk: {rel}")
        return path

    def _write_artifacts(self, row: Report, *, formats: list[str]) -> dict[str, str]:
        root = Path(settings.REPORT_STORAGE_ROOT) / str(row.organization_id)
        root.mkdir(parents=True, exist_ok=True)
        summary = row.summary or {}
        report_type = (
            row.report_type.value if hasattr(row.report_type, "value") else str(row.report_type)
        )
        artifacts: dict[str, str] = {}

        if "csv" in formats:
            csv_path = root / f"{row.id}.csv"
            write_csv_report(csv_path, summary)
            artifacts["csv"] = str(csv_path)

        if "pdf" in formats:
            pdf_path = root / f"{row.id}.pdf"
            write_pdf_report(
                pdf_path,
                title=row.title,
                report_type=report_type,
                period_start=row.period_start.isoformat() if row.period_start else None,
                period_end=row.period_end.isoformat() if row.period_end else None,
                summary=summary,
            )
            artifacts["pdf"] = str(pdf_path)

        return artifacts

    def _organizations(self, organization_id: UUID | None) -> list[Organization]:
        stmt = select(Organization).where(Organization.is_active.is_(True))
        if organization_id is not None:
            stmt = stmt.where(Organization.id == organization_id)
        return list(self._db.scalars(stmt).all())

    @staticmethod
    def _serialize(row: Report) -> dict[str, Any]:
        from app.services.report_service import ReportService

        return ReportService._serialize(row)
