"""AWS resource inventory + metrics collectors."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cloud.cloudwatch import CloudWatchService
from app.cloud.cost_explorer import CostExplorerService
from app.cloud.ec2 import EC2Service
from app.cloud.exceptions import AWSNotConfiguredError, CloudError
from app.cloud.rds import RDSService
from app.cloud.s3 import S3Service
from app.core.config import settings
from app.core.logging import get_logger
from app.models.cloud_metric import CloudMetric
from app.models.cloud_resource import CloudResource
from app.models.enums import CloudProvider, ResourceStatus, ResourceType
from app.models.organization import Organization

logger = get_logger(__name__)

_STATUS_MAP = {
    "running": ResourceStatus.RUNNING,
    "available": ResourceStatus.RUNNING,
    "stopped": ResourceStatus.STOPPED,
    "stopping": ResourceStatus.STOPPED,
    "terminated": ResourceStatus.TERMINATED,
    "shutting-down": ResourceStatus.TERMINATED,
    "deleting": ResourceStatus.TERMINATED,
}


class AWSResourceInventoryCollector:
    """Discover EC2 / RDS / S3 resources and upsert into ``cloud_resources``."""

    def __init__(self, db: Session, *, region: str | None = None) -> None:
        self._db = db
        self._region = region or settings.AWS_REGION
        self._ec2 = EC2Service(self._region)
        self._rds = RDSService(self._region)
        self._s3 = S3Service(self._region)

    def sync_organization(self, organization: Organization) -> dict[str, Any]:
        discovered = [
            *self._ec2.list_instances(),
            *self._rds.list_instances(),
            *self._s3.list_buckets(),
        ]
        upserted = 0
        now = datetime.now(UTC)
        for item in discovered:
            resource_id = item.get("resource_id")
            if not resource_id:
                continue
            resource = self._upsert_resource(organization.id, item, now)
            if resource:
                upserted += 1
        self._db.flush()
        return {
            "organization_id": str(organization.id),
            "discovered": len(discovered),
            "upserted": upserted,
            "region": self._region,
        }

    def _upsert_resource(
        self,
        organization_id: UUID,
        item: dict[str, Any],
        now: datetime,
    ) -> CloudResource | None:
        resource_type = ResourceType(item["resource_type"])
        status = _STATUS_MAP.get(str(item.get("status", "")).lower(), ResourceStatus.UNKNOWN)
        existing = self._db.scalar(
            select(CloudResource).where(
                CloudResource.organization_id == organization_id,
                CloudResource.provider == CloudProvider.AWS,
                CloudResource.resource_id == item["resource_id"],
            )
        )
        if existing is None:
            existing = CloudResource(
                organization_id=organization_id,
                provider=CloudProvider.AWS,
                resource_type=resource_type,
                resource_id=item["resource_id"],
                first_seen_at=now,
            )
            self._db.add(existing)

        existing.resource_name = item.get("resource_name")
        existing.region = item.get("region") or self._region
        existing.status = status
        existing.tags = item.get("tags") or {}
        existing.extra_metadata = item.get("metadata") or {}
        existing.last_seen_at = now
        return existing


class AWSMetricsCollector:
    """
    Collect Cost Explorer + CloudWatch metrics and persist ``cloud_metrics``.

    Optionally syncs inventory first so resource-scoped metrics have FKs.
    """

    def __init__(self, db: Session, *, region: str | None = None) -> None:
        self._db = db
        self._region = region or settings.AWS_REGION
        self._cost = CostExplorerService()
        self._cloudwatch = CloudWatchService(self._region)
        self._inventory = AWSResourceInventoryCollector(db, region=self._region)

    def collect(
        self,
        organization: Organization,
        *,
        sync_inventory: bool = True,
    ) -> dict[str, Any]:
        if not settings.AWS_ENABLED:
            raise AWSNotConfiguredError("AWS integration is disabled (AWS_ENABLED=false)")

        inventory_result: dict[str, Any] | None = None
        if sync_inventory:
            inventory_result = self._inventory.sync_organization(organization)

        inserted = 0
        now = datetime.now(UTC)
        errors: list[str] = []

        # Account-level daily cost
        try:
            daily_cost = self._cost.get_daily_unblended_cost()
            if daily_cost is not None:
                self._db.add(
                    CloudMetric(
                        organization_id=organization.id,
                        cloud_resource_id=None,
                        metric_name="daily_cost",
                        metric_value=daily_cost,
                        unit="USD",
                        recorded_at=now,
                        dimensions={
                            "source": "cost_explorer",
                            "provider": "aws",
                            "granularity": "DAILY",
                        },
                    )
                )
                inserted += 1
        except CloudError as exc:
            errors.append(f"cost_explorer: {exc}")
            logger.warning("Cost Explorer collection failed: %s", exc)

        # Resource-scoped CloudWatch CPU for EC2 / RDS
        resources = self._db.scalars(
            select(CloudResource).where(
                CloudResource.organization_id == organization.id,
                CloudResource.provider == CloudProvider.AWS,
            )
        ).all()

        end = now
        start = now - timedelta(hours=settings.AWS_CLOUDWATCH_LOOKBACK_HOURS)

        for resource in resources:
            try:
                value = self._cpu_for_resource(resource, start=start, end=end)
            except CloudError as exc:
                errors.append(f"{resource.resource_id}: {exc}")
                continue
            if value is None:
                continue
            self._db.add(
                CloudMetric(
                    organization_id=organization.id,
                    cloud_resource_id=resource.id,
                    metric_name="cpu_utilization",
                    metric_value=Decimal(str(round(value, 6))),
                    unit="Percent",
                    recorded_at=now,
                    dimensions={
                        "source": "cloudwatch",
                        "provider": "aws",
                        "resource_type": resource.resource_type.value,
                    },
                )
            )
            inserted += 1

        self._db.flush()
        return {
            "organization_id": str(organization.id),
            "metrics_inserted": inserted,
            "inventory": inventory_result,
            "errors": errors,
            "recorded_at": now.isoformat(),
            "mode": "aws",
        }

    def _cpu_for_resource(
        self,
        resource: CloudResource,
        *,
        start: datetime,
        end: datetime,
    ) -> float | None:
        if resource.resource_type == ResourceType.EC2:
            return self._cloudwatch.get_ec2_cpu_average(
                resource.resource_id,
                start_time=start,
                end_time=end,
            )
        if resource.resource_type == ResourceType.RDS:
            return self._cloudwatch.get_rds_cpu_average(
                resource.resource_id,
                start_time=start,
                end_time=end,
            )
        return None
