"""S3 inventory API wrapper."""

from __future__ import annotations

from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from app.cloud.clients import get_s3_client
from app.cloud.exceptions import AWSClientError
from app.core.logging import get_logger

logger = get_logger(__name__)


class S3Service:
    """Discover S3 buckets and basic metadata."""

    def __init__(self, region_name: str | None = None) -> None:
        self._client = get_s3_client(region_name)
        self._region = region_name

    def list_buckets(self) -> list[dict[str, Any]]:
        """Return normalized S3 bucket records."""
        try:
            response = self._client.list_buckets()
        except (ClientError, BotoCoreError) as exc:
            raise AWSClientError(f"S3 list_buckets failed: {exc}") from exc

        buckets: list[dict[str, Any]] = []
        for bucket in response.get("Buckets", []):
            name = bucket.get("Name")
            if not name:
                continue
            region = self._bucket_region(name)
            buckets.append(
                {
                    "resource_id": name,
                    "resource_name": name,
                    "resource_type": "s3",
                    "region": region,
                    "status": "running",
                    "tags": self._bucket_tags(name),
                    "metadata": {
                        "creation_date": bucket.get("CreationDate").isoformat()
                        if bucket.get("CreationDate")
                        else None,
                    },
                }
            )
        return buckets

    def _bucket_region(self, name: str) -> str | None:
        try:
            response = self._client.get_bucket_location(Bucket=name)
            # AWS returns None for us-east-1
            location = response.get("LocationConstraint")
            return location or "us-east-1"
        except (ClientError, BotoCoreError):
            return self._region

    def _bucket_tags(self, name: str) -> dict[str, str]:
        try:
            response = self._client.get_bucket_tagging(Bucket=name)
            return {tag["Key"]: tag["Value"] for tag in response.get("TagSet", []) if "Key" in tag}
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code")
            if code in {"NoSuchTagSet", "NoSuchTagSetError", "404"}:
                return {}
            logger.debug("Unable to read tags for bucket %s: %s", name, code)
            return {}
        except BotoCoreError:
            return {}
