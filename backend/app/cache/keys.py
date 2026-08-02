"""Central Redis key namespaces and default TTLs."""

from __future__ import annotations

from enum import IntEnum
from uuid import UUID


class RedisDB(IntEnum):
    """
    Logical Redis database separation.

    Redis Cluster ignores numbered DBs — key prefixes remain the
    primary isolation mechanism; DBs help on standalone Redis.
    """

    CACHE = 0
    SESSION = 1
    CELERY_BROKER = 2
    CELERY_BACKEND = 3


# Key prefixes (always applied, Cluster-safe)
PREFIX = "cloudpilot"
CACHE_PREFIX = f"{PREFIX}:cache"
SESSION_PREFIX = f"{PREFIX}:session"
DASHBOARD_PREFIX = f"{PREFIX}:dashboard"
FORECAST_PREFIX = f"{PREFIX}:forecast"

# Pub/Sub channels
CHANNEL_DASHBOARD_UPDATED = f"{PREFIX}:events:dashboard_updated"
CHANNEL_FORECAST_READY = f"{PREFIX}:events:forecast_ready"
CHANNEL_ALERTS = f"{PREFIX}:events:alerts"
CHANNEL_CACHE_INVALIDATE = f"{PREFIX}:events:cache_invalidate"

# Default TTLs (seconds)
DEFAULT_CACHE_TTL = 300  # 5 minutes
DASHBOARD_CACHE_TTL = 120  # 2 minutes
FORECAST_CACHE_TTL = 900  # 15 minutes
SESSION_TTL = 86400  # 24 hours


def cache_key(*parts: str | UUID | int) -> str:
    """Build a general-purpose cache key: cloudpilot:cache:..."""
    return _join(CACHE_PREFIX, *parts)


def session_key(session_id: str) -> str:
    """Build a session key: cloudpilot:session:{id}"""
    return f"{SESSION_PREFIX}:{session_id}"


def dashboard_key(organization_id: UUID | str, *parts: str) -> str:
    """Build a dashboard cache key scoped to an organization."""
    return _join(DASHBOARD_PREFIX, str(organization_id), *parts)


def forecast_key(organization_id: UUID | str, *parts: str) -> str:
    """Build a forecast cache key scoped to an organization."""
    return _join(FORECAST_PREFIX, str(organization_id), *parts)


def dashboard_pattern(organization_id: UUID | str | None = None) -> str:
    """Glob pattern for invalidating dashboard keys."""
    if organization_id is None:
        return f"{DASHBOARD_PREFIX}:*"
    return f"{DASHBOARD_PREFIX}:{organization_id}:*"


def forecast_pattern(organization_id: UUID | str | None = None) -> str:
    """Glob pattern for invalidating forecast keys."""
    if organization_id is None:
        return f"{FORECAST_PREFIX}:*"
    return f"{FORECAST_PREFIX}:{organization_id}:*"


def _join(prefix: str, *parts: str | UUID | int) -> str:
    normalized = [prefix, *[str(part) for part in parts if part is not None and str(part) != ""]]
    return ":".join(normalized)
