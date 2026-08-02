"""Forecast analytics — historical series, predictions, trends, breakdown."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.cloud_metric import CloudMetric
from app.models.cloud_resource import CloudResource
from app.models.forecast import Forecast


class ForecastAnalyticsService:
    """Aggregate org-scoped series for the Forecast workspace UI."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_analytics(
        self,
        organization_id: UUID,
        *,
        days: int = 90,
    ) -> dict[str, Any]:
        days = max(7, min(days, 365))
        since = datetime.now(UTC) - timedelta(days=days)

        historical = self._historical_daily_cost(organization_id, since)
        predictions = self._predictions(organization_id)
        trend = self._trend_analysis(historical, predictions)
        breakdown = self._cost_breakdown(organization_id)

        return {
            "organization_id": str(organization_id),
            "generated_at": datetime.now(UTC).isoformat(),
            "window_days": days,
            "historical": historical,
            "predictions": predictions,
            "trend": trend,
            "breakdown": breakdown,
        }

    def _historical_daily_cost(
        self,
        organization_id: UUID,
        since: datetime,
    ) -> list[dict[str, Any]]:
        """
        Prefer account-level daily_cost rows; fall back to summing all daily_cost metrics.
        """
        account_rows = self._db.execute(
            select(
                func.date_trunc("day", CloudMetric.recorded_at).label("day"),
                func.sum(CloudMetric.metric_value).label("cost"),
            )
            .where(
                CloudMetric.organization_id == organization_id,
                CloudMetric.metric_name == "daily_cost",
                CloudMetric.cloud_resource_id.is_(None),
                CloudMetric.recorded_at >= since,
            )
            .group_by("day")
            .order_by("day")
        ).all()

        if account_rows:
            return [
                {
                    "date": row.day.date().isoformat()
                    if hasattr(row.day, "date")
                    else str(row.day)[:10],
                    "actual_cost": float(row.cost or 0),
                }
                for row in account_rows
            ]

        all_rows = self._db.execute(
            select(
                func.date_trunc("day", CloudMetric.recorded_at).label("day"),
                func.sum(CloudMetric.metric_value).label("cost"),
            )
            .where(
                CloudMetric.organization_id == organization_id,
                CloudMetric.metric_name == "daily_cost",
                CloudMetric.recorded_at >= since,
            )
            .group_by("day")
            .order_by("day")
        ).all()

        return [
            {
                "date": row.day.date().isoformat()
                if hasattr(row.day, "date")
                else str(row.day)[:10],
                "actual_cost": float(row.cost or 0),
            }
            for row in all_rows
        ]

    def _predictions(self, organization_id: UUID) -> list[dict[str, Any]]:
        rows = self._db.scalars(
            select(Forecast)
            .where(Forecast.organization_id == organization_id)
            .order_by(Forecast.forecast_date.asc())
            .limit(120)
        ).all()
        return [
            {
                "id": str(r.id),
                "date": r.forecast_date.isoformat(),
                "predicted_cost": float(r.predicted_cost),
                "lower_bound": float(r.lower_bound) if r.lower_bound is not None else None,
                "upper_bound": float(r.upper_bound) if r.upper_bound is not None else None,
                "horizon_days": r.horizon_days,
                "currency": r.currency,
            }
            for r in rows
        ]

    def _trend_analysis(
        self,
        historical: list[dict[str, Any]],
        predictions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        costs = [float(p["actual_cost"]) for p in historical]
        predicted = [float(p["predicted_cost"]) for p in predictions]

        latest = costs[-1] if costs else None
        avg_7d = _mean(costs[-7:]) if costs else None
        avg_30d = _mean(costs[-30:]) if costs else None
        prev_7d = _mean(costs[-14:-7]) if len(costs) >= 14 else None
        change_7d_pct = None
        if avg_7d is not None and prev_7d not in (None, 0):
            change_7d_pct = ((avg_7d - prev_7d) / abs(prev_7d)) * 100.0

        slope = _linear_slope(costs[-30:] if len(costs) >= 2 else costs)
        direction = "flat"
        if slope is not None:
            if slope > 0.5:
                direction = "up"
            elif slope < -0.5:
                direction = "down"

        volatility = _stdev(costs[-30:]) if len(costs) >= 2 else None
        next_forecast = predicted[0] if predicted else None
        forecast_vs_avg = None
        if next_forecast is not None and avg_7d not in (None, 0):
            forecast_vs_avg = ((next_forecast - avg_7d) / abs(avg_7d)) * 100.0

        return {
            "latest_actual": latest,
            "avg_7d": avg_7d,
            "avg_30d": avg_30d,
            "change_7d_pct": change_7d_pct,
            "direction": direction,
            "slope_per_day": slope,
            "volatility_30d": volatility,
            "next_predicted": next_forecast,
            "forecast_vs_7d_avg_pct": forecast_vs_avg,
            "historical_points": len(costs),
            "prediction_points": len(predicted),
        }

    def _cost_breakdown(self, organization_id: UUID) -> dict[str, list[dict[str, Any]]]:
        resources = self._db.scalars(
            select(CloudResource).where(CloudResource.organization_id == organization_id)
        ).all()

        by_type: dict[str, float] = defaultdict(float)
        by_region: dict[str, float] = defaultdict(float)
        by_provider: dict[str, float] = defaultdict(float)

        for r in resources:
            cost = float(r.monthly_cost_estimate or 0)
            rtype = (
                r.resource_type.value if hasattr(r.resource_type, "value") else str(r.resource_type)
            )
            provider = r.provider.value if hasattr(r.provider, "value") else str(r.provider)
            by_type[rtype] += cost
            by_region[r.region or "unknown"] += cost
            by_provider[provider] += cost

        return {
            "by_type": _sorted_breakdown(by_type),
            "by_region": _sorted_breakdown(by_region),
            "by_provider": _sorted_breakdown(by_provider),
        }


def _mean(values: list[float]) -> float | None:
    if not values:
        return None
    return sum(values) / len(values)


def _stdev(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    mean = sum(values) / len(values)
    var = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    return var**0.5


def _linear_slope(values: list[float]) -> float | None:
    n = len(values)
    if n < 2:
        return None
    xs = list(range(n))
    x_mean = (n - 1) / 2
    y_mean = sum(values) / n
    num = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, values, strict=True))
    den = sum((x - x_mean) ** 2 for x in xs)
    if den == 0:
        return 0.0
    return num / den


def _sorted_breakdown(mapping: dict[str, float]) -> list[dict[str, Any]]:
    items = [{"key": k, "cost": float(v)} for k, v in mapping.items() if v]
    items.sort(key=lambda x: x["cost"], reverse=True)
    return items
