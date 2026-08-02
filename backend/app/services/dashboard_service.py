"""Dashboard aggregation service."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cache.dashboard_cache import DashboardCache
from app.models.alert import Alert
from app.models.cloud_resource import CloudResource
from app.models.enums import AlertStatus, AlertType, RecommendationStatus
from app.models.forecast import Forecast
from app.models.recommendation import Recommendation


class DashboardService:
    """Build org-scoped FinOps dashboard summaries."""

    def __init__(
        self,
        db: Session,
        *,
        cache: DashboardCache | None = None,
    ) -> None:
        self._db = db
        self._cache = cache or DashboardCache()

    def get_summary(self, organization_id: UUID, *, use_cache: bool = True) -> dict[str, Any]:
        if use_cache:
            cached = self._cache.get_summary(organization_id)
            if cached is not None:
                cached["cache_hit"] = True
                return cached

        payload = self._build_summary(organization_id)
        payload["cache_hit"] = False
        try:
            self._cache.set_summary(organization_id, payload)
        except Exception:  # noqa: BLE001 — cache is best-effort
            pass
        return payload

    def _build_summary(self, organization_id: UUID) -> dict[str, Any]:
        resource_count = (
            self._db.scalar(
                select(func.count())
                .select_from(CloudResource)
                .where(CloudResource.organization_id == organization_id)
            )
            or 0
        )
        cost_sum = self._db.scalar(
            select(func.coalesce(func.sum(CloudResource.monthly_cost_estimate), 0)).where(
                CloudResource.organization_id == organization_id
            )
        )
        open_anomalies = (
            self._db.scalar(
                select(func.count())
                .select_from(Alert)
                .where(
                    Alert.organization_id == organization_id,
                    Alert.alert_type == AlertType.ANOMALY,
                    Alert.status == AlertStatus.OPEN,
                )
            )
            or 0
        )
        pending_recs = (
            self._db.scalar(
                select(func.count())
                .select_from(Recommendation)
                .where(
                    Recommendation.organization_id == organization_id,
                    Recommendation.status == RecommendationStatus.PENDING,
                )
            )
            or 0
        )
        savings = self._db.scalar(
            select(func.coalesce(func.sum(Recommendation.estimated_monthly_savings), 0)).where(
                Recommendation.organization_id == organization_id,
                Recommendation.status == RecommendationStatus.PENDING,
            )
        )
        latest_forecast = self._db.scalar(
            select(Forecast)
            .where(Forecast.organization_id == organization_id)
            .order_by(Forecast.created_at.desc())
            .limit(1)
        )

        monthly_cost = float(cost_sum) if isinstance(cost_sum, (Decimal, float, int)) else 0.0
        potential_savings = float(savings) if isinstance(savings, (Decimal, float, int)) else 0.0

        return {
            "organization_id": str(organization_id),
            "generated_at": datetime.now(UTC).isoformat(),
            "kpis": {
                "resource_count": int(resource_count),
                "estimated_monthly_cost": monthly_cost,
                "open_anomalies": int(open_anomalies),
                "pending_recommendations": int(pending_recs),
                "potential_monthly_savings": potential_savings,
                "latest_forecast_cost": (
                    float(latest_forecast.predicted_cost) if latest_forecast else None
                ),
                "latest_forecast_date": (
                    latest_forecast.forecast_date.isoformat() if latest_forecast else None
                ),
            },
        }
