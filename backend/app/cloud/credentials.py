"""
Secure AWS credential resolution.

Priority (production-safe default chain):

1. Explicit env keys (``AWS_ACCESS_KEY_ID`` / ``AWS_SECRET_ACCESS_KEY``)
2. Named profile (``AWS_PROFILE``)
3. AWS Secrets Manager secret (JSON with AccessKeyId / SecretAccessKey)
4. Boto3 default chain (IAM role, shared credentials file, SSO, …)

Secrets are never logged. Prefer IAM roles in deployed environments and
keep long-lived keys out of source control (``.env`` only, gitignored).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.cloud.exceptions import AWSCredentialsError
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class AWSCredentialBundle:
    """In-memory credential material (do not persist or log)."""

    access_key_id: str | None = None
    secret_access_key: str | None = None
    session_token: str | None = None
    profile_name: str | None = None
    source: str = "default_chain"


def _fetch_secrets_manager_credentials(secret_id: str, region: str) -> AWSCredentialBundle:
    """
    Load access keys from AWS Secrets Manager.

    Expected secret JSON shape:
    ``{"AccessKeyId": "...", "SecretAccessKey": "...", "SessionToken": "...?"}``
    """
    # Use the default chain / role to *read* the secret — never embed keys here.
    client = boto3.client("secretsmanager", region_name=region)
    try:
        response = client.get_secret_value(SecretId=secret_id)
    except (ClientError, BotoCoreError) as exc:
        raise AWSCredentialsError(f"Failed to read Secrets Manager secret: {secret_id}") from exc

    raw = response.get("SecretString")
    if not raw:
        raise AWSCredentialsError("Secrets Manager secret has no SecretString payload")

    try:
        payload: dict[str, Any] = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AWSCredentialsError("Secrets Manager secret is not valid JSON") from exc

    access_key = payload.get("AccessKeyId") or payload.get("aws_access_key_id")
    secret_key = payload.get("SecretAccessKey") or payload.get("aws_secret_access_key")
    token = payload.get("SessionToken") or payload.get("aws_session_token")
    if not access_key or not secret_key:
        raise AWSCredentialsError(
            "Secrets Manager JSON must include AccessKeyId and SecretAccessKey"
        )

    logger.info("Loaded AWS credentials from Secrets Manager", extra={"secret_id": secret_id})
    return AWSCredentialBundle(
        access_key_id=access_key,
        secret_access_key=secret_key,
        session_token=token,
        source="secrets_manager",
    )


@lru_cache
def resolve_aws_credentials() -> AWSCredentialBundle:
    """
    Resolve credentials once per process using the secure priority chain.

    Returns a bundle that may be empty (default chain / IAM role).
    """
    if settings.AWS_SECRETS_MANAGER_SECRET_ID:
        return _fetch_secrets_manager_credentials(
            settings.AWS_SECRETS_MANAGER_SECRET_ID,
            settings.AWS_REGION,
        )

    if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
        logger.info("Using AWS credentials from environment variables")
        access_key = settings.AWS_ACCESS_KEY_ID.strip().strip("'\"")
        secret_key = settings.AWS_SECRET_ACCESS_KEY.strip().strip("'\"")
        session_token = settings.AWS_SESSION_TOKEN.strip().strip("'\"") if settings.AWS_SESSION_TOKEN else None
        return AWSCredentialBundle(
            access_key_id=access_key,
            secret_access_key=secret_key,
            session_token=session_token,
            source="environment",
        )

    if settings.AWS_PROFILE:
        logger.info("Using AWS named profile", extra={"profile": settings.AWS_PROFILE})
        return AWSCredentialBundle(profile_name=settings.AWS_PROFILE, source="profile")

    logger.info("Using AWS default credential provider chain (IAM role / shared config)")
    return AWSCredentialBundle(source="default_chain")


def clear_credential_cache() -> None:
    """Clear cached credentials (tests / rotation)."""
    resolve_aws_credentials.cache_clear()
