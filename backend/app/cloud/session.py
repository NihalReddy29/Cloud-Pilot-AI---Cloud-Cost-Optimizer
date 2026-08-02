"""Boto3 session factory."""

from __future__ import annotations

from functools import lru_cache

import boto3
from boto3.session import Session

from app.cloud.credentials import resolve_aws_credentials
from app.core.config import settings


@lru_cache
def get_boto3_session(region_name: str | None = None) -> Session:
    """
    Build a reusable boto3 ``Session``.

    Region defaults to ``settings.AWS_REGION``. Endpoint overrides
    (LocalStack) are applied at client-creation time, not on the session.
    """
    region = region_name or settings.AWS_REGION
    creds = resolve_aws_credentials()

    if creds.profile_name:
        return boto3.Session(profile_name=creds.profile_name, region_name=region)

    if creds.access_key_id and creds.secret_access_key:
        return boto3.Session(
            aws_access_key_id=creds.access_key_id,
            aws_secret_access_key=creds.secret_access_key,
            aws_session_token=creds.session_token,
            region_name=region,
        )

    return boto3.Session(region_name=region)


def clear_session_cache() -> None:
    """Drop cached sessions (tests / credential rotation)."""
    get_boto3_session.cache_clear()
