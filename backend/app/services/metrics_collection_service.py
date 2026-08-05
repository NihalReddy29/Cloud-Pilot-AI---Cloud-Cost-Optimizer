"""Cloud metrics collection — AWS when enabled, deterministic stub otherwise."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cloud.collectors import AWSMetricsCollector
from app.cloud.exceptions import CloudError
from app.core.config import settings
from app.core.logging import get_logger
from app.models.cloud_metric import CloudMetric
from app.models.cloud_resource import CloudResource
from app.models.enums import CloudProvider, ResourceStatus, ResourceType
from app.models.organization import Organization

logger = get_logger(__name__)


class MetricsCollectionService:
    """
    Collect and persist cloud cost/utilization metrics.

    When ``AWS_ENABLED=true`` and credentials resolve, uses Cost Explorer +
    CloudWatch (+ optional inventory sync). Otherwise falls back to a local
    stub so Celery pipelines remain runnable without AWS.
    """

    def __init__(self, db: Session) -> None:
        self._db = db

    def collect(self, organization_id: UUID | None = None) -> dict[str, Any]:
        orgs = self._organizations(organization_id)
        if settings.AWS_ENABLED:
            return self._collect_aws(orgs)
        return self._collect_stub(orgs)

    def _collect_aws(self, orgs: list[Organization]) -> dict[str, Any]:
        collector = AWSMetricsCollector(self._db)
        org_results: list[dict[str, Any]] = []
        total_inserted = 0
        for org in orgs:
            try:
                result = collector.collect(
                    org,
                    sync_inventory=settings.AWS_SYNC_INVENTORY_ON_COLLECT,
                )
                org_results.append(result)
                total_inserted += int(result.get("metrics_inserted") or 0)
            except CloudError as exc:
                logger.warning(
                    "AWS metrics collection failed for org %s: %s",
                    org.id,
                    exc,
                )
                org_results.append(
                    {
                        "organization_id": str(org.id),
                        "metrics_inserted": 0,
                        "errors": [str(exc)],
                        "mode": "aws_error",
                    }
                )

        return {
            "organizations": len(orgs),
            "metrics_inserted": total_inserted,
            "mode": "aws",
            "results": org_results,
            "recorded_at": datetime.now(UTC).isoformat(),
        }

    def _collect_stub(self, orgs: list[Organization]) -> dict[str, Any]:
        inserted = 0
        now = datetime.now(UTC)

        for org in orgs:
            resources = list(
                self._db.scalars(
                    select(CloudResource).where(CloudResource.organization_id == org.id)
                ).all()
            )

            # If org has no resources yet, seed a realistic set of demo resources
            if not resources:
                demo_resources_data = [
                    {
                        "resource_id": "i-0a1b2c3d4e5f67890",
                        "resource_name": "web-prod-api-server",
                        "resource_type": ResourceType.EC2,
                        "region": "us-east-1",
                        "status": ResourceStatus.RUNNING,
                        "monthly_cost_estimate": Decimal("182.5000"),
                        "tags": {"Environment": "production", "Team": "backend"},
                        "extra_metadata": {"instance_type": "t3.large", "vpc_id": "vpc-012345678"},
                    },
                    {
                        "resource_id": "i-0987654321fedcba0",
                        "resource_name": "dev-sandbox-worker",
                        "resource_type": ResourceType.EC2,
                        "region": "us-east-1",
                        "status": ResourceStatus.STOPPED,
                        "monthly_cost_estimate": Decimal("14.4000"),
                        "tags": {"Environment": "development", "Team": "devops"},
                        "extra_metadata": {"instance_type": "t3.micro", "vpc_id": "vpc-012345678"},
                    },
                    {
                        "resource_id": "db-postgres-prod-primary",
                        "resource_name": "prod-postgres-cluster",
                        "resource_type": ResourceType.RDS,
                        "region": "us-east-1",
                        "status": ResourceStatus.RUNNING,
                        "monthly_cost_estimate": Decimal("340.0000"),
                        "tags": {"Environment": "production", "Engine": "postgres"},
                        "extra_metadata": {
                            "instance_class": "db.m5.large",
                            "allocated_storage": 100,
                        },
                    },
                    {
                        "resource_id": "company-data-backups-bucket",
                        "resource_name": "company-data-backups-bucket",
                        "resource_type": ResourceType.S3,
                        "region": "us-east-1",
                        "status": ResourceStatus.RUNNING,
                        "monthly_cost_estimate": Decimal("65.2000"),
                        "tags": {"StorageClass": "Standard"},
                        "extra_metadata": {"creation_date": "2024-01-15T00:00:00Z"},
                    },
                    {
                        "resource_id": "i-0c7f8a9b0c1d2e3f4",
                        "resource_name": "analytics-batch-processor",
                        "resource_type": ResourceType.EC2,
                        "region": "us-east-1",
                        "status": ResourceStatus.RUNNING,
                        "monthly_cost_estimate": Decimal("248.0000"),
                        "tags": {"Environment": "production", "Team": "data"},
                        "extra_metadata": {"instance_type": "c5.xlarge", "vpc_id": "vpc-012345678"},
                    },
                ]
                new_resources = []
                for item in demo_resources_data:
                    res = CloudResource(
                        organization_id=org.id,
                        provider=CloudProvider.AWS,
                        resource_type=item["resource_type"],
                        resource_id=item["resource_id"],
                        resource_name=item["resource_name"],
                        region=item["region"],
                        status=item["status"],
                        monthly_cost_estimate=item["monthly_cost_estimate"],
                        tags=item["tags"],
                        extra_metadata=item["extra_metadata"],
                        first_seen_at=now,
                        last_seen_at=now,
                    )
                    self._db.add(res)
                    new_resources.append(res)
                self._db.flush()
                resources = new_resources

            self._db.add(
                CloudMetric(
                    organization_id=org.id,
                    cloud_resource_id=None,
                    metric_name="daily_cost",
                    metric_value=Decimal("42.500000"),
                    unit="USD",
                    recorded_at=now,
                    dimensions={"source": "collector_stub", "provider": "aws"},
                )
            )
            inserted += 1

            for resource in resources:
                self._db.add(
                    CloudMetric(
                        organization_id=org.id,
                        cloud_resource_id=resource.id,
                        metric_name="cpu_utilization",
                        metric_value=Decimal("23.500000"),
                        unit="Percent",
                        recorded_at=now,
                        dimensions={"source": "collector_stub"},
                    )
                )
                inserted += 1

        self._db.flush()
        logger.info(
            "Collected stub cloud metrics",
            extra={"organizations": len(orgs), "metrics_inserted": inserted},
        )
        return {
            "organizations": len(orgs),
            "metrics_inserted": inserted,
            "mode": "stub",
            "recorded_at": now.isoformat(),
        }

    def _organizations(self, organization_id: UUID | None) -> list[Organization]:
        stmt = select(Organization).where(Organization.is_active.is_(True))
        if organization_id is not None:
            stmt = stmt.where(Organization.id == organization_id)
        return list(self._db.scalars(stmt).all())
