"""FastAPI dependencies for Redis / cache services."""

from __future__ import annotations

from functools import lru_cache

from app.cache.cache_service import CacheService
from app.cache.dashboard_cache import DashboardCache
from app.cache.forecast_cache import ForecastCache
from app.cache.pubsub import PubSubService
from app.cache.session_store import SessionStore
from app.core.config import settings


@lru_cache
def get_cache_service() -> CacheService:
    """Shared general-purpose cache service."""
    return CacheService(default_ttl=settings.CACHE_DEFAULT_TTL)


@lru_cache
def get_session_store() -> SessionStore:
    """Shared session store."""
    return SessionStore(default_ttl=settings.CACHE_SESSION_TTL)


@lru_cache
def get_dashboard_cache() -> DashboardCache:
    """Shared dashboard cache."""
    return DashboardCache(default_ttl=settings.CACHE_DASHBOARD_TTL)


@lru_cache
def get_forecast_cache() -> ForecastCache:
    """Shared forecast cache."""
    return ForecastCache(default_ttl=settings.CACHE_FORECAST_TTL)


@lru_cache
def get_pubsub_service() -> PubSubService:
    """Shared Pub/Sub service."""
    return PubSubService()
