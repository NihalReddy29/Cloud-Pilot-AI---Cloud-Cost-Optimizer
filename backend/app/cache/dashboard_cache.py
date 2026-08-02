"""Dashboard-specific Redis cache."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from redis import Redis

from app.cache.cache_service import CacheService
from app.cache.keys import (
    DASHBOARD_CACHE_TTL,
    dashboard_key,
    dashboard_pattern,
)
from app.cache.redis_client import get_cache_redis
from app.core.logging import get_logger

logger = get_logger(__name__)


class DashboardCache:
    """
    Cache for expensive dashboard aggregations.

    Keys are always scoped by organization to enforce tenant isolation.
    """

    def __init__(
        self,
        client: Redis | None = None,
        *,
        default_ttl: int = DASHBOARD_CACHE_TTL,
    ) -> None:
        self._cache = CacheService(client or get_cache_redis(), default_ttl=default_ttl)
        self._ttl = default_ttl

    def get_summary(self, organization_id: UUID | str) -> dict[str, Any] | None:
        value = self._cache.get(dashboard_key(organization_id, "summary"))
        return value if isinstance(value, dict) else None

    def set_summary(
        self,
        organization_id: UUID | str,
        payload: dict[str, Any],
        *,
        ttl: int | None = None,
    ) -> bool:
        return self._cache.set(
            dashboard_key(organization_id, "summary"),
            payload,
            ttl=ttl if ttl is not None else self._ttl,
        )

    def get_section(
        self,
        organization_id: UUID | str,
        section: str,
    ) -> Any | None:
        return self._cache.get(dashboard_key(organization_id, section))

    def set_section(
        self,
        organization_id: UUID | str,
        section: str,
        payload: Any,
        *,
        ttl: int | None = None,
    ) -> bool:
        return self._cache.set(
            dashboard_key(organization_id, section),
            payload,
            ttl=ttl if ttl is not None else self._ttl,
        )

    def get_or_set_summary(
        self,
        organization_id: UUID | str,
        factory,
        *,
        ttl: int | None = None,
    ) -> Any:
        key = dashboard_key(organization_id, "summary")
        return self._cache.get_or_set(key, factory, ttl=ttl if ttl is not None else self._ttl)

    def invalidate(self, organization_id: UUID | str) -> int:
        """Drop all dashboard keys for an organization."""
        deleted = self._cache.invalidate_pattern(dashboard_pattern(organization_id))
        logger.info(
            "Invalidated dashboard cache",
            extra={"organization_id": str(organization_id), "keys": deleted},
        )
        return deleted
