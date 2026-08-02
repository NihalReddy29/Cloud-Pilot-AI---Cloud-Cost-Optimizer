"""
Reusable Redis cache service with TTL support.

Serializes values as JSON. Supports get/set/delete, get-or-set, and
pattern-based invalidation.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, TypeVar

import redis
from redis import Redis

from app.cache.keys import DEFAULT_CACHE_TTL, cache_key
from app.cache.redis_client import get_cache_redis
from app.core.logging import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


class CacheService:
    """
    Generic key/value cache backed by Redis.

    Example:
        cache = CacheService()
        cache.set("stats:daily", {"cost": 12.5}, ttl=60)
        data = cache.get("stats:daily")
    """

    def __init__(
        self,
        client: Redis | None = None,
        *,
        default_ttl: int = DEFAULT_CACHE_TTL,
        key_prefix_builder: Callable[..., str] | None = None,
    ) -> None:
        self._client = client or get_cache_redis()
        self._default_ttl = default_ttl
        self._key_builder = key_prefix_builder or cache_key

    @property
    def client(self) -> Redis:
        """Underlying Redis client."""
        return self._client

    def build_key(self, *parts: Any) -> str:
        """Build a namespaced cache key."""
        return self._key_builder(*[str(part) for part in parts])

    def get(self, key: str) -> Any | None:
        """Return deserialized value or None on miss / error."""
        try:
            raw = self._client.get(key)
        except redis.RedisError as exc:
            logger.warning("Cache GET failed for %s: %s", key, exc)
            return None
        if raw is None:
            return None
        return self._deserialize(raw)

    def set(self, key: str, value: Any, ttl: int | None = None) -> bool:
        """
        Store a JSON-serializable value.

        Args:
            key: Full Redis key (use `build_key` for namespacing).
            value: JSON-serializable payload.
            ttl: Seconds to live. ``None`` uses default TTL.
                 Pass ``0`` for no expiry (not recommended for production caches).
        """
        payload = self._serialize(value)
        expire = self._default_ttl if ttl is None else ttl
        try:
            if expire and expire > 0:
                return bool(self._client.setex(key, expire, payload))
            return bool(self._client.set(key, payload))
        except (redis.RedisError, TypeError, ValueError) as exc:
            logger.warning("Cache SET failed for %s: %s", key, exc)
            return False

    def delete(self, *keys: str) -> int:
        """Delete one or more keys. Returns number deleted."""
        if not keys:
            return 0
        try:
            return int(self._client.delete(*keys))
        except redis.RedisError as exc:
            logger.warning("Cache DELETE failed: %s", exc)
            return 0

    def exists(self, key: str) -> bool:
        """Return True if the key exists."""
        try:
            return bool(self._client.exists(key))
        except redis.RedisError:
            return False

    def ttl(self, key: str) -> int:
        """
        Remaining TTL in seconds.

        Returns -2 if key missing, -1 if no expiry, or seconds remaining.
        """
        try:
            return int(self._client.ttl(key))
        except redis.RedisError:
            return -2

    def get_or_set(
        self,
        key: str,
        factory: Callable[[], T],
        ttl: int | None = None,
    ) -> T | Any:
        """
        Return cached value or compute, store, and return it.

        On Redis failure, still returns `factory()` (cache-aside fallback).
        """
        cached = self.get(key)
        if cached is not None:
            return cached
        value = factory()
        self.set(key, value, ttl=ttl)
        return value

    def invalidate_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching a glob pattern.

        Uses SCAN to avoid blocking Redis with KEYS on large datasets.
        """
        deleted = 0
        try:
            for key in self._client.scan_iter(match=pattern, count=100):
                deleted += self.delete(key)
        except redis.RedisError as exc:
            logger.warning("Cache invalidate_pattern failed for %s: %s", pattern, exc)
        return deleted

    def ping(self) -> bool:
        """Health helper."""
        try:
            return bool(self._client.ping())
        except redis.RedisError:
            return False

    @staticmethod
    def _serialize(value: Any) -> str:
        return json.dumps(value, default=str, separators=(",", ":"))

    @staticmethod
    def _deserialize(raw: str) -> Any:
        return json.loads(raw)
