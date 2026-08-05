"""
AWS S3 Buckets API — live scan endpoint.

Returns every S3 bucket visible to the configured credentials,
including buckets that contain zero objects.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.cloud.credentials import resolve_aws_credentials
from app.cloud.exceptions import AWSClientError, AWSCredentialsError, AWSNotConfiguredError
from app.cloud.s3 import S3Service, _human_size
from app.core.config import settings
from app.core.logging import get_logger
from app.dependencies.auth import CurrentUser

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    summary="List S3 buckets (live AWS scan)",
    description=(
        "Performs a live AWS scan and returns all S3 buckets — including empty ones. "
        "Requires AWS_ENABLED=true and valid credentials in the environment."
    ),
)
def list_s3_buckets(current_user: CurrentUser) -> dict[str, Any]:  # noqa: ARG001
    """
    Scan the AWS account for S3 buckets and return detailed metadata.

    Every bucket is included regardless of object count. Empty buckets
    show object_count=0 and total_size_bytes=0 without error.
    """
    if not settings.AWS_ENABLED:
        return {
            "success": False,
            "error": "AWS integration is disabled. Set AWS_ENABLED=true in your .env file.",
            "buckets": [],
            "total_buckets": 0,
        }

    # Validate that credentials are configured before calling AWS
    try:
        creds = resolve_aws_credentials()
    except AWSCredentialsError as exc:
        return {
            "success": False,
            "error": f"AWS credentials are invalid or missing: {exc}",
            "buckets": [],
            "total_buckets": 0,
        }

    if creds.source == "default_chain" and not creds.access_key_id:
        # No explicit credentials configured — likely unconfigured
        return {
            "success": False,
            "error": (
                "No AWS credentials found. Please set AWS_ACCESS_KEY_ID and "
                "AWS_SECRET_ACCESS_KEY in your backend/.env file."
            ),
            "buckets": [],
            "total_buckets": 0,
        }

    try:
        svc = S3Service(settings.AWS_REGION)
        raw_buckets = svc.list_buckets()
    except (AWSClientError, AWSNotConfiguredError) as exc:
        logger.warning("S3 scan failed: %s", exc)
        return {
            "success": False,
            "error": str(exc),
            "buckets": [],
            "total_buckets": 0,
        }

    buckets = []
    for b in raw_buckets:
        meta = b.get("metadata") or {}
        obj_count: int = meta.get("object_count", 0) or 0
        size_bytes: int = meta.get("total_size_bytes", 0) or 0
        buckets.append(
            {
                "name": b["resource_name"],
                "region": b.get("region") or settings.AWS_REGION,
                "creation_date": meta.get("creation_date"),
                "object_count": obj_count,
                "total_size_bytes": size_bytes,
                "total_size_human": _human_size(size_bytes),
                "tags": b.get("tags") or {},
                "status": b.get("status", "running"),
            }
        )

    logger.info(
        "S3 scan complete",
        extra={"user": str(current_user.id), "bucket_count": len(buckets)},
    )

    return {
        "success": True,
        "total_buckets": len(buckets),
        "region_scanned": settings.AWS_REGION,
        "buckets": buckets,
    }
