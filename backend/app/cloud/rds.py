"""RDS inventory API wrapper."""

from __future__ import annotations

from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from app.cloud.clients import get_rds_client
from app.cloud.exceptions import AWSClientError
from app.core.logging import get_logger

logger = get_logger(__name__)


class RDSService:
    """Discover and describe RDS DB instances."""

    def __init__(self, region_name: str | None = None) -> None:
        self._client = get_rds_client(region_name)
        self._region = region_name

    def list_instances(self) -> list[dict[str, Any]]:
        """Return normalized RDS instance records."""
        try:
            paginator = self._client.get_paginator("describe_db_instances")
            instances: list[dict[str, Any]] = []
            for page in paginator.paginate():
                for db in page.get("DBInstances", []):
                    instances.append(self._normalize(db))
            return instances
        except (ClientError, BotoCoreError) as exc:
            raise AWSClientError(f"RDS describe_db_instances failed: {exc}") from exc

    def _normalize(self, db: dict[str, Any]) -> dict[str, Any]:
        status = (db.get("DBInstanceStatus") or "unknown").lower()
        return {
            "resource_id": db.get("DBInstanceIdentifier"),
            "resource_name": db.get("DBInstanceIdentifier"),
            "resource_type": "rds",
            "region": self._region,
            "status": status,
            "engine": db.get("Engine"),
            "instance_class": db.get("DBInstanceClass"),
            "tags": {},
            "metadata": {
                "engine_version": db.get("EngineVersion"),
                "multi_az": db.get("MultiAZ"),
                "storage_type": db.get("StorageType"),
                "allocated_storage": db.get("AllocatedStorage"),
                "endpoint": (db.get("Endpoint") or {}).get("Address"),
            },
        }
