"""Cache refresh job — warm dashboard/forecast caches and publish events."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cache.dashboard_cache import DashboardCache
from app.cache.forecast_cache import ForecastCache
from app.cache.pubsub import PubSubService
from app.core.logging import get_logger
from app.models.cloud_resource import CloudResource
from app.models.forecast import Forecast
from app.models.organization import Organization

logger = get_logger(__name__)


class CacheRefreshService:
    """Invalidate + warm org caches so the API serves hot data."""

    def __init__(
        self,
        db: Session,
        *,
        dashboard_cache: DashboardCache | None = None,
        forecast_cache: ForecastCache | None = None,
        pubsub: PubSubService | None = None,
    ) -> None:
        self._db = db
        self._dashboard = dashboard_cache or DashboardCache()
        self._forecast = forecast_cache or ForecastCache()
        self._pubsub = pubsub or PubSubService()

    def refresh(self, organization_id: UUID | None = None) -> dict[str, Any]:
        orgs = self._organizations(organization_id)
        warmed = 0

        for org in orgs:
            self._dashboard.invalidate(org.id)
            self._forecast.invalidate(org.id)

            resource_count = (
                self._db.scalar(
                    select(func.count())
                    .select_from(CloudResource)
                    .where(CloudResource.organization_id == org.id)
                )
                or 0
            )

            latest_forecast = self._db.scalar(
                select(Forecast)
                .where(Forecast.organization_id == org.id)
                .order_by(Forecast.created_at.desc())
                .limit(1)
            )

            summary = {
                "organization_id": str(org.id),
                "resource_count": int(resource_count),
                "source": "cache_refresh_job",
            }
            self._dashboard.set_summary(org.id, summary)

            forecast_payload = {
                "organization_id": str(org.id),
                "predicted_cost": float(latest_forecast.predicted_cost)
                if latest_forecast
                else None,
                "horizon_days": latest_forecast.horizon_days if latest_forecast else 30,
                "source": "cache_refresh_job",
            }
            self._forecast.set(org.id, forecast_payload, horizon_days=30)

            self._pubsub.publish_dashboard_updated(str(org.id), reason="cache_refresh")
            self._pubsub.publish_forecast_ready(str(org.id), reason="cache_refresh")
            self._pubsub.publish_cache_invalidate("dashboard+forecast", str(org.id))
            warmed += 1

        logger.info("Cache refresh complete", extra={"organizations_warmed": warmed})
        return {"organizations_warmed": warmed}

    def _organizations(self, organization_id: UUID | None) -> list[Organization]:
        stmt = select(Organization).where(Organization.is_active.is_(True))
        if organization_id is not None:
            stmt = stmt.where(Organization.id == organization_id)
        return list(self._db.scalars(stmt).all())
