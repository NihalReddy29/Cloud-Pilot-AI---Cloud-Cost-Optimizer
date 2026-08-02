"""Alert generation job service."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cache.pubsub import PubSubService
from app.core.logging import get_logger
from app.models.alert import Alert
from app.models.enums import AlertSeverity, AlertStatus, AlertType
from app.models.forecast import Forecast
from app.models.organization import Organization

logger = get_logger(__name__)


class AlertGenerationService:
    """
    Raise alerts from forecast / anomaly signals.

    Stub rule: if latest predicted cost exceeds a soft threshold, open a
    forecast alert (idempotent enough for hourly runs in demo mode).
    """

    COST_THRESHOLD = Decimal("1000.0000")

    def __init__(self, db: Session, *, pubsub: PubSubService | None = None) -> None:
        self._db = db
        self._pubsub = pubsub or PubSubService()

    def generate(self, organization_id: UUID | None = None) -> dict[str, Any]:
        orgs = self._organizations(organization_id)
        created = 0

        for org in orgs:
            latest = self._db.scalar(
                select(Forecast)
                .where(Forecast.organization_id == org.id)
                .order_by(Forecast.created_at.desc())
                .limit(1)
            )
            if latest is None:
                continue
            if latest.predicted_cost < self.COST_THRESHOLD:
                continue

            alert = Alert(
                organization_id=org.id,
                cloud_resource_id=None,
                alert_type=AlertType.FORECAST,
                severity=AlertSeverity.MEDIUM,
                status=AlertStatus.OPEN,
                title="Forecasted spend above threshold",
                message=(
                    f"Predicted 30-day cost {latest.predicted_cost} USD exceeds "
                    f"threshold {self.COST_THRESHOLD} USD."
                ),
                metric_value=latest.predicted_cost,
                threshold_value=self.COST_THRESHOLD,
                extra_metadata={
                    "source": "alert_job",
                    "forecast_id": str(latest.id),
                    "generated_at": datetime.now(UTC).isoformat(),
                },
            )
            self._db.add(alert)
            self._pubsub.publish_alert(
                str(org.id),
                severity=AlertSeverity.MEDIUM.value,
                alert_type=AlertType.FORECAST.value,
            )
            created += 1

        self._db.flush()
        logger.info("Alerts generated", extra={"alerts_created": created})
        return {"alerts_created": created, "organizations": len(orgs)}

    def _organizations(self, organization_id: UUID | None) -> list[Organization]:
        stmt = select(Organization).where(Organization.is_active.is_(True))
        if organization_id is not None:
            stmt = stmt.where(Organization.id == organization_id)
        return list(self._db.scalars(stmt).all())
