"""IAM API wrapper (identity / permission introspection)."""

from __future__ import annotations

from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from app.cloud.clients import get_iam_client, get_sts_client
from app.cloud.exceptions import AWSClientError
from app.core.logging import get_logger

logger = get_logger(__name__)


class IAMService:
    """
    Lightweight IAM helpers for FinOps / security context.

    Used to verify caller identity and list roles relevant to the account.
    Does not mutate IAM policy documents.
    """

    def __init__(self) -> None:
        self._iam = get_iam_client()
        self._sts = get_sts_client()

    def get_caller_identity(self) -> dict[str, str]:
        """Return account / ARN / user id for the active credentials."""
        try:
            response = self._sts.get_caller_identity()
        except (ClientError, BotoCoreError) as exc:
            raise AWSClientError(f"STS get_caller_identity failed: {exc}") from exc
        return {
            "account": str(response.get("Account", "")),
            "arn": str(response.get("Arn", "")),
            "user_id": str(response.get("UserId", "")),
        }

    def list_roles(self, *, path_prefix: str = "/", max_items: int = 100) -> list[dict[str, Any]]:
        """List IAM roles (paginated, capped)."""
        try:
            paginator = self._iam.get_paginator("list_roles")
            roles: list[dict[str, Any]] = []
            for page in paginator.paginate(PathPrefix=path_prefix):
                for role in page.get("Roles", []):
                    roles.append(
                        {
                            "role_name": role.get("RoleName"),
                            "arn": role.get("Arn"),
                            "path": role.get("Path"),
                            "create_date": role.get("CreateDate").isoformat()
                            if role.get("CreateDate")
                            else None,
                        }
                    )
                    if len(roles) >= max_items:
                        return roles
            return roles
        except (ClientError, BotoCoreError) as exc:
            raise AWSClientError(f"IAM list_roles failed: {exc}") from exc

    def list_users(self, *, max_items: int = 100) -> list[dict[str, Any]]:
        """List IAM users (paginated, capped)."""
        try:
            paginator = self._iam.get_paginator("list_users")
            users: list[dict[str, Any]] = []
            for page in paginator.paginate():
                for user in page.get("Users", []):
                    users.append(
                        {
                            "user_name": user.get("UserName"),
                            "arn": user.get("Arn"),
                            "create_date": user.get("CreateDate").isoformat()
                            if user.get("CreateDate")
                            else None,
                        }
                    )
                    if len(users) >= max_items:
                        return users
            return users
        except (ClientError, BotoCoreError) as exc:
            raise AWSClientError(f"IAM list_users failed: {exc}") from exc
