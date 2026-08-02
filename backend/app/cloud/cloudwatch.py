"""CloudWatch metrics API wrapper."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from app.cloud.clients import get_cloudwatch_client
from app.cloud.exceptions import AWSClientError
from app.core.logging import get_logger

logger = get_logger(__name__)


class CloudWatchService:
    """Read CloudWatch metrics for EC2 / RDS / custom namespaces."""

    def __init__(self, region_name: str | None = None) -> None:
        self._client = get_cloudwatch_client(region_name)

    def get_metric_statistics(
        self,
        *,
        namespace: str,
        metric_name: str,
        dimensions: list[dict[str, str]],
        start_time: datetime,
        end_time: datetime,
        period: int = 3600,
        statistics: list[str] | None = None,
        unit: str | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch aggregated datapoints for a metric."""
        params: dict[str, Any] = {
            "Namespace": namespace,
            "MetricName": metric_name,
            "Dimensions": dimensions,
            "StartTime": start_time,
            "EndTime": end_time,
            "Period": period,
            "Statistics": statistics or ["Average", "Maximum"],
        }
        if unit:
            params["Unit"] = unit
        try:
            response = self._client.get_metric_statistics(**params)
        except (ClientError, BotoCoreError) as exc:
            raise AWSClientError(f"CloudWatch get_metric_statistics failed: {exc}") from exc
        datapoints = list(response.get("Datapoints", []))
        datapoints.sort(key=lambda item: item.get("Timestamp") or datetime.min)
        return datapoints

    def get_ec2_cpu_average(
        self,
        instance_id: str,
        *,
        start_time: datetime,
        end_time: datetime,
        period: int = 3600,
    ) -> float | None:
        """Return latest average CPU utilization for an EC2 instance."""
        points = self.get_metric_statistics(
            namespace="AWS/EC2",
            metric_name="CPUUtilization",
            dimensions=[{"Name": "InstanceId", "Value": instance_id}],
            start_time=start_time,
            end_time=end_time,
            period=period,
            statistics=["Average"],
            unit="Percent",
        )
        if not points:
            return None
        return float(points[-1]["Average"])

    def get_rds_cpu_average(
        self,
        db_instance_id: str,
        *,
        start_time: datetime,
        end_time: datetime,
        period: int = 3600,
    ) -> float | None:
        """Return latest average CPU utilization for an RDS instance."""
        points = self.get_metric_statistics(
            namespace="AWS/RDS",
            metric_name="CPUUtilization",
            dimensions=[{"Name": "DBInstanceIdentifier", "Value": db_instance_id}],
            start_time=start_time,
            end_time=end_time,
            period=period,
            statistics=["Average"],
            unit="Percent",
        )
        if not points:
            return None
        return float(points[-1]["Average"])
