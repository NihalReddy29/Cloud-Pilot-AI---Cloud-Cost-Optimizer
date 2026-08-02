"""Stored forecast listing service (DB rows)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.pagination import Page, PaginationParams, SortParams, apply_sorting, paginate
from app.core.exceptions import NotFoundError
from app.models.forecast import Forecast


class ForecastQueryService:
    """List / get persisted forecasts with pagination and sorting."""

    SORTABLE = {
        "created_at": Forecast.created_at,
        "forecast_date": Forecast.forecast_date,
        "predicted_cost": Forecast.predicted_cost,
        "horizon_days": Forecast.horizon_days,
    }

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_forecasts(
        self,
        organization_id: UUID,
        *,
        pagination: PaginationParams,
        sort: SortParams,
        min_cost: float | None = None,
        max_cost: float | None = None,
    ) -> Page[dict[str, Any]]:
        stmt = select(Forecast).where(Forecast.organization_id == organization_id)
        if min_cost is not None:
            stmt = stmt.where(Forecast.predicted_cost >= min_cost)
        if max_cost is not None:
            stmt = stmt.where(Forecast.predicted_cost <= max_cost)
        stmt = apply_sorting(stmt, Forecast, sort, allowed=self.SORTABLE)
        rows, total = paginate(self._db, stmt, pagination)
        return Page.from_parts(
            [self._serialize(r) for r in rows],
            total=total,
            pagination=pagination,
        )

    def get_forecast(self, organization_id: UUID, forecast_id: UUID) -> dict[str, Any]:
        row = self._db.scalar(
            select(Forecast).where(
                Forecast.id == forecast_id,
                Forecast.organization_id == organization_id,
            )
        )
        if row is None:
            raise NotFoundError(f"Forecast not found: {forecast_id}")
        return self._serialize(row)

    @staticmethod
    def _serialize(row: Forecast) -> dict[str, Any]:
        return {
            "id": str(row.id),
            "organization_id": str(row.organization_id),
            "cloud_resource_id": str(row.cloud_resource_id) if row.cloud_resource_id else None,
            "model_registry_id": str(row.model_registry_id) if row.model_registry_id else None,
            "forecast_date": row.forecast_date.isoformat(),
            "horizon_days": row.horizon_days,
            "predicted_cost": float(row.predicted_cost),
            "lower_bound": float(row.lower_bound) if row.lower_bound is not None else None,
            "upper_bound": float(row.upper_bound) if row.upper_bound is not None else None,
            "currency": row.currency,
            "features_snapshot": row.features_snapshot or {},
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
