"""Forecast-specific Redis cache."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from redis import Redis

from app.cache.cache_service import CacheService
from app.cache.keys import FORECAST_CACHE_TTL, forecast_key, forecast_pattern
from app.cache.redis_client import get_cache_redis
from app.core.logging import get_logger

logger = get_logger(__name__)


class ForecastCache:
    """
    Cache for ML forecast payloads.

    Longer TTL than dashboard because forecasts change less frequently
    and are expensive to recompute.
    """

    def __init__(
        self,
        client: Redis | None = None,
        *,
        default_ttl: int = FORECAST_CACHE_TTL,
    ) -> None:
        self._cache = CacheService(client or get_cache_redis(), default_ttl=default_ttl)
        self._ttl = default_ttl

    def get(
        self,
        organization_id: UUID | str,
        *,
        resource_id: str | None = None,
        horizon_days: int = 30,
    ) -> dict[str, Any] | None:
        key = self._key(organization_id, resource_id=resource_id, horizon_days=horizon_days)
        value = self._cache.get(key)
        return value if isinstance(value, dict) else None

    def set(
        self,
        organization_id: UUID | str,
        payload: dict[str, Any],
        *,
        resource_id: str | None = None,
        horizon_days: int = 30,
        ttl: int | None = None,
    ) -> bool:
        key = self._key(organization_id, resource_id=resource_id, horizon_days=horizon_days)
        return self._cache.set(key, payload, ttl=ttl if ttl is not None else self._ttl)

    def get_or_set(
        self,
        organization_id: UUID | str,
        factory,
        *,
        resource_id: str | None = None,
        horizon_days: int = 30,
        ttl: int | None = None,
    ) -> Any:
        key = self._key(organization_id, resource_id=resource_id, horizon_days=horizon_days)
        return self._cache.get_or_set(key, factory, ttl=ttl if ttl is not None else self._ttl)

    def invalidate(self, organization_id: UUID | str) -> int:
        deleted = self._cache.invalidate_pattern(forecast_pattern(organization_id))
        logger.info(
            "Invalidated forecast cache",
            extra={"organization_id": str(organization_id), "keys": deleted},
        )
        return deleted

    @staticmethod
    def _key(
        organization_id: UUID | str,
        *,
        resource_id: str | None,
        horizon_days: int,
    ) -> str:
        scope = resource_id or "org"
        return forecast_key(organization_id, scope, f"h{horizon_days}")
