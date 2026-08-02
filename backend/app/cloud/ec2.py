"""EC2 inventory API wrapper."""

from __future__ import annotations

from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from app.cloud.clients import get_ec2_client
from app.cloud.exceptions import AWSClientError
from app.core.logging import get_logger

logger = get_logger(__name__)


class EC2Service:
    """Discover and describe EC2 instances."""

    def __init__(self, region_name: str | None = None) -> None:
        self._client = get_ec2_client(region_name)
        self._region = region_name

    def list_instances(self) -> list[dict[str, Any]]:
        """Return normalized EC2 instance records."""
        try:
            paginator = self._client.get_paginator("describe_instances")
            instances: list[dict[str, Any]] = []
            for page in paginator.paginate():
                for reservation in page.get("Reservations", []):
                    for instance in reservation.get("Instances", []):
                        instances.append(self._normalize(instance))
            return instances
        except (ClientError, BotoCoreError) as exc:
            raise AWSClientError(f"EC2 describe_instances failed: {exc}") from exc

    def _normalize(self, instance: dict[str, Any]) -> dict[str, Any]:
        tags = {tag["Key"]: tag["Value"] for tag in instance.get("Tags", []) if "Key" in tag}
        state = (instance.get("State") or {}).get("Name", "unknown")
        return {
            "resource_id": instance.get("InstanceId"),
            "resource_name": tags.get("Name"),
            "resource_type": "ec2",
            "region": self._region,
            "status": state,
            "instance_type": instance.get("InstanceType"),
            "availability_zone": (instance.get("Placement") or {}).get("AvailabilityZone"),
            "tags": tags,
            "metadata": {
                "launch_time": instance.get("LaunchTime").isoformat()
                if instance.get("LaunchTime")
                else None,
                "platform": instance.get("PlatformDetails") or instance.get("Platform"),
                "vpc_id": instance.get("VpcId"),
                "private_ip": instance.get("PrivateIpAddress"),
                "public_ip": instance.get("PublicIpAddress"),
            },
        }
