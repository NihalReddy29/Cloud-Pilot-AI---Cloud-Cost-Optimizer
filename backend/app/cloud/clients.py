"""
Reusable boto3 clients for CloudPilot AI.

All AWS service wrappers should obtain clients through this factory so
credentials, region, and endpoint configuration stay consistent.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from botocore.client import BaseClient
from botocore.config import Config

from app.cloud.session import get_boto3_session
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Cost Explorer is only available in us-east-1.
COST_EXPLORER_REGION = "us-east-1"


def _botocore_config() -> Config:
    return Config(
        retries={
            "max_attempts": settings.AWS_RETRY_MAX_ATTEMPTS,
            "mode": settings.AWS_RETRY_MODE,
        },
        connect_timeout=5,
        read_timeout=60,
    )


def _client_kwargs(region_name: str) -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "region_name": region_name,
        "config": _botocore_config(),
    }
    if settings.AWS_ENDPOINT_URL:
        kwargs["endpoint_url"] = settings.AWS_ENDPOINT_URL
    return kwargs


@lru_cache
def get_aws_client(service_name: str, region_name: str | None = None) -> BaseClient:
    """
    Return a cached boto3 client for ``service_name``.

    Examples: ``ec2``, ``rds``, ``s3``, ``iam``, ``cloudwatch``, ``ce``.
    """
    region = region_name or (COST_EXPLORER_REGION if service_name == "ce" else settings.AWS_REGION)
    session = get_boto3_session(region)
    client = session.client(service_name, **_client_kwargs(region))
    logger.debug(
        "Created AWS client",
        extra={"service": service_name, "region": region},
    )
    return client


def get_cloudwatch_client(region_name: str | None = None) -> BaseClient:
    return get_aws_client("cloudwatch", region_name)


def get_cost_explorer_client() -> BaseClient:
    """Cost Explorer client (always us-east-1 unless endpoint override)."""
    return get_aws_client("ce", COST_EXPLORER_REGION)


def get_ec2_client(region_name: str | None = None) -> BaseClient:
    return get_aws_client("ec2", region_name)


def get_rds_client(region_name: str | None = None) -> BaseClient:
    return get_aws_client("rds", region_name)


def get_s3_client(region_name: str | None = None) -> BaseClient:
    return get_aws_client("s3", region_name)


def get_iam_client(region_name: str | None = None) -> BaseClient:
    # IAM is global; region still required by botocore for signing context.
    return get_aws_client("iam", region_name or settings.AWS_REGION)


def get_sts_client(region_name: str | None = None) -> BaseClient:
    return get_aws_client("sts", region_name)


def get_secretsmanager_client(region_name: str | None = None) -> BaseClient:
    return get_aws_client("secretsmanager", region_name)


def clear_client_cache() -> None:
    """Clear cached clients (tests / region switch)."""
    get_aws_client.cache_clear()
