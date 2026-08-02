"""Build typed FinOps report summary payloads from live org data."""

from __future__ import annotations

from datetime import date
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.api.pagination import PaginationParams, SortParams
from app.models.enums import ReportType
from app.services.dashboard_service import DashboardService
from app.services.forecast_analytics_service import ForecastAnalyticsService
from app.services.list_query_service import RecommendationQueryService
from app.services.resource_service import ResourceService


class ReportContentBuilder:
    """Assemble JSON summaries for monthly / forecast / recommendation reports."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def build(
        self,
        organization_id: UUID,
        report_type: ReportType,
        *,
        period_start: date | None = None,
        period_end: date | None = None,
    ) -> dict[str, Any]:
        if report_type == ReportType.FORECAST:
            return self._forecast(organization_id, period_start, period_end)
        if report_type == ReportType.RECOMMENDATIONS:
            return self._recommendations(organization_id, period_start, period_end)
        if report_type == ReportType.ANOMALIES:
            return self._anomalies(organization_id, period_start, period_end)
        if report_type == ReportType.EXECUTIVE:
            return self._executive(organization_id, period_start, period_end)
        # cost_summary == monthly cost report
        return self._monthly(organization_id, period_start, period_end)

    def _monthly(
        self,
        organization_id: UUID,
        period_start: date | None,
        period_end: date | None,
    ) -> dict[str, Any]:
        dash = DashboardService(self._db).get_summary(organization_id, use_cache=False)
        resources = ResourceService(self._db).list_resources(
            organization_id,
            pagination=PaginationParams(page=1, page_size=10),
            sort=SortParams(sort_by="monthly_cost_estimate", sort_order="desc"),
        )
        kpis = dash.get("kpis") or {}
        return {
            "report_kind": "monthly",
            "period_start": period_start.isoformat() if period_start else None,
            "period_end": period_end.isoformat() if period_end else None,
            "kpis": {
                "estimated_monthly_cost": kpis.get("estimated_monthly_cost"),
                "resource_count": kpis.get("resource_count"),
                "open_anomalies": kpis.get("open_anomalies"),
                "pending_recommendations": kpis.get("pending_recommendations"),
                "potential_monthly_savings": kpis.get("potential_monthly_savings"),
            },
            "highlights": [
                f"Tracked {kpis.get('resource_count', 0)} resources",
                f"Estimated monthly cost {kpis.get('estimated_monthly_cost', 0)}",
                f"Potential savings {kpis.get('potential_monthly_savings', 0)}",
            ],
            "resources": [
                {
                    "name": r.get("resource_name"),
                    "type": r.get("resource_type"),
                    "region": r.get("region"),
                    "monthly_cost": r.get("monthly_cost_estimate"),
                    "status": r.get("status"),
                }
                for r in resources.items
            ],
            "notes": {
                "source": "dashboard_inventory",
                "generated_from": "ReportContentBuilder.monthly",
            },
        }

    def _forecast(
        self,
        organization_id: UUID,
        period_start: date | None,
        period_end: date | None,
    ) -> dict[str, Any]:
        analytics = ForecastAnalyticsService(self._db).get_analytics(organization_id, days=90)
        trend = analytics.get("trend") or {}
        predictions = analytics.get("predictions") or []
        return {
            "report_kind": "forecast",
            "period_start": period_start.isoformat() if period_start else None,
            "period_end": period_end.isoformat() if period_end else None,
            "kpis": {
                "latest_actual": trend.get("latest_actual"),
                "avg_7d": trend.get("avg_7d"),
                "avg_30d": trend.get("avg_30d"),
                "next_predicted": trend.get("next_predicted"),
                "direction": trend.get("direction"),
                "prediction_points": trend.get("prediction_points"),
            },
            "forecast": {
                "change_7d_pct": trend.get("change_7d_pct"),
                "forecast_vs_7d_avg_pct": trend.get("forecast_vs_7d_avg_pct"),
                "volatility_30d": trend.get("volatility_30d"),
                "window_days": analytics.get("window_days"),
            },
            "forecast_points": [
                {
                    "date": p.get("date"),
                    "predicted_cost": p.get("predicted_cost"),
                    "lower_bound": p.get("lower_bound"),
                    "upper_bound": p.get("upper_bound"),
                }
                for p in predictions[:30]
            ],
            "highlights": [
                f"Trend direction: {trend.get('direction', 'unknown')}",
                f"Next predicted cost: {trend.get('next_predicted')}",
                f"7-day average: {trend.get('avg_7d')}",
            ],
            "notes": {"source": "forecast_analytics"},
        }

    def _recommendations(
        self,
        organization_id: UUID,
        period_start: date | None,
        period_end: date | None,
    ) -> dict[str, Any]:
        page = RecommendationQueryService(self._db).list(
            organization_id,
            pagination=PaginationParams(page=1, page_size=50),
            sort=SortParams(sort_by="estimated_monthly_savings", sort_order="desc"),
        )
        items = page.items
        total_savings = sum(float(i.get("estimated_monthly_savings") or 0) for i in items)
        pending = [i for i in items if i.get("status") == "pending"]
        return {
            "report_kind": "recommendations",
            "period_start": period_start.isoformat() if period_start else None,
            "period_end": period_end.isoformat() if period_end else None,
            "kpis": {
                "recommendation_count": page.meta.total,
                "loaded": len(items),
                "pending_count": len(pending),
                "potential_monthly_savings": round(total_savings, 2),
            },
            "recommendations": [
                {
                    "title": r.get("title"),
                    "category": r.get("category"),
                    "status": r.get("status"),
                    "savings": r.get("estimated_monthly_savings"),
                    "confidence": r.get("confidence_score"),
                }
                for r in items[:40]
            ],
            "highlights": [
                f"{len(pending)} pending recommendations",
                f"Potential monthly savings {round(total_savings, 2)}",
            ],
            "notes": {"source": "recommendation_query"},
        }

    def _anomalies(
        self,
        organization_id: UUID,
        period_start: date | None,
        period_end: date | None,
    ) -> dict[str, Any]:
        from app.services.list_query_service import AnomalyQueryService

        page = AnomalyQueryService(self._db).list(
            organization_id,
            pagination=PaginationParams(page=1, page_size=40),
            sort=SortParams(sort_by="created_at", sort_order="desc"),
        )
        return {
            "report_kind": "anomalies",
            "period_start": period_start.isoformat() if period_start else None,
            "period_end": period_end.isoformat() if period_end else None,
            "kpis": {"anomaly_count": page.meta.total},
            "highlights": [f"{page.meta.total} anomaly alerts in scope"],
            "resources": [
                {
                    "title": a.get("title"),
                    "severity": a.get("severity"),
                    "status": a.get("status"),
                    "metric_value": a.get("metric_value"),
                }
                for a in page.items
            ],
            "notes": {"source": "anomaly_query"},
        }

    def _executive(
        self,
        organization_id: UUID,
        period_start: date | None,
        period_end: date | None,
    ) -> dict[str, Any]:
        monthly = self._monthly(organization_id, period_start, period_end)
        forecast = self._forecast(organization_id, period_start, period_end)
        recs = self._recommendations(organization_id, period_start, period_end)
        return {
            "report_kind": "executive",
            "period_start": period_start.isoformat() if period_start else None,
            "period_end": period_end.isoformat() if period_end else None,
            "kpis": {
                **(monthly.get("kpis") or {}),
                "next_predicted": (forecast.get("kpis") or {}).get("next_predicted"),
                "recommendation_savings": (recs.get("kpis") or {}).get("potential_monthly_savings"),
            },
            "highlights": (monthly.get("highlights") or [])
            + (forecast.get("highlights") or [])[:2]
            + (recs.get("highlights") or [])[:2],
            "forecast": forecast.get("forecast"),
            "recommendations": (recs.get("recommendations") or [])[:10],
            "resources": (monthly.get("resources") or [])[:8],
            "notes": {"source": "executive_rollup"},
        }
