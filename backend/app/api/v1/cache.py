"""
Cache introspection / demo endpoints (protected).

These exist to verify Redis wiring in development and for operators.
Domain dashboard/forecast APIs will reuse the same services later.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from app.cache.cache_service import CacheService
from app.cache.dashboard_cache import DashboardCache
from app.cache.forecast_cache import ForecastCache
from app.cache.keys import RedisDB
from app.cache.pubsub import PubSubService
from app.cache.redis_client import check_redis_connection
from app.cache.session_store import SessionStore
from app.core.config import settings
from app.dependencies.auth import CurrentUser
from app.dependencies.cache import (
    get_cache_service,
    get_dashboard_cache,
    get_forecast_cache,
    get_pubsub_service,
    get_session_store,
)

router = APIRouter()


class CacheSetRequest(BaseModel):
    key: str = Field(min_length=1, max_length=256)
    value: Any
    ttl: int | None = Field(default=None, ge=0, le=86400)


class CacheSetResponse(BaseModel):
    key: str
    stored: bool
    ttl: int


class SessionCreateRequest(BaseModel):
    data: dict[str, Any] = Field(default_factory=dict)
    ttl: int | None = Field(default=None, ge=1, le=604800)


class SessionCreateResponse(BaseModel):
    session_id: str


class PubSubPublishRequest(BaseModel):
    channel: str = Field(min_length=1, max_length=256)
    message: dict[str, Any]


@router.get("/status")
def cache_status(current_user: CurrentUser) -> dict[str, Any]:
    """Show Redis connectivity across logical databases."""
    _ = current_user
    return {
        "cache_db": {
            "db": settings.REDIS_CACHE_DB,
            "ok": check_redis_connection(RedisDB.CACHE),
        },
        "session_db": {
            "db": settings.REDIS_SESSION_DB,
            "ok": check_redis_connection(RedisDB.SESSION),
        },
        "celery_broker": settings.celery_broker,
        "celery_backend": settings.celery_backend,
        "ttls": {
            "default": settings.CACHE_DEFAULT_TTL,
            "dashboard": settings.CACHE_DASHBOARD_TTL,
            "forecast": settings.CACHE_FORECAST_TTL,
            "session": settings.CACHE_SESSION_TTL,
        },
    }


@router.post("/set", response_model=CacheSetResponse)
def cache_set(
    payload: CacheSetRequest,
    current_user: CurrentUser,
    cache: CacheService = Depends(get_cache_service),
) -> CacheSetResponse:
    """Set a general cache entry with optional TTL."""
    key = cache.build_key("manual", str(current_user.organization_id), payload.key)
    stored = cache.set(key, payload.value, ttl=payload.ttl)
    return CacheSetResponse(key=key, stored=stored, ttl=cache.ttl(key))


@router.get("/get/{key}")
def cache_get(
    key: str,
    current_user: CurrentUser,
    cache: CacheService = Depends(get_cache_service),
) -> dict[str, Any]:
    """Get a general cache entry previously set via /cache/set."""
    full_key = cache.build_key("manual", str(current_user.organization_id), key)
    value = cache.get(full_key)
    return {
        "key": full_key,
        "hit": value is not None,
        "value": value,
        "ttl": cache.ttl(full_key),
    }


@router.post("/sessions", response_model=SessionCreateResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    payload: SessionCreateRequest,
    current_user: CurrentUser,
    sessions: SessionStore = Depends(get_session_store),
) -> SessionCreateResponse:
    """Create a Redis-backed session for the current user."""
    session_id = sessions.create(
        payload.data,
        ttl=payload.ttl,
        user_id=current_user.id,
    )
    return SessionCreateResponse(session_id=session_id)


@router.get("/sessions/{session_id}")
def read_session(
    session_id: str,
    current_user: CurrentUser,
    sessions: SessionStore = Depends(get_session_store),
) -> dict[str, Any]:
    """Read a session (must belong to the current user when user_id is set)."""
    data = sessions.get(session_id)
    if data is None:
        return {"found": False, "data": None}
    if data.get("user_id") and data["user_id"] != str(current_user.id):
        return {"found": False, "data": None}
    return {"found": True, "data": data}


@router.post("/dashboard/demo")
def dashboard_cache_demo(
    current_user: CurrentUser,
    dashboard: DashboardCache = Depends(get_dashboard_cache),
    pubsub: PubSubService = Depends(get_pubsub_service),
) -> dict[str, Any]:
    """Write/read an org-scoped dashboard summary (demo)."""
    org_id: UUID = current_user.organization_id

    def _build() -> dict[str, Any]:
        return {
            "organization_id": str(org_id),
            "total_monthly_cost": 1234.56,
            "resource_count": 12,
            "source": "demo-factory",
        }

    summary = dashboard.get_or_set_summary(org_id, _build)
    pubsub.publish_dashboard_updated(str(org_id), reason="demo")
    return {"summary": summary, "ttl": settings.CACHE_DASHBOARD_TTL}


@router.post("/forecast/demo")
def forecast_cache_demo(
    current_user: CurrentUser,
    forecasts: ForecastCache = Depends(get_forecast_cache),
    pubsub: PubSubService = Depends(get_pubsub_service),
) -> dict[str, Any]:
    """Write/read an org-scoped forecast payload (demo)."""
    org_id = current_user.organization_id

    def _build() -> dict[str, Any]:
        return {
            "organization_id": str(org_id),
            "horizon_days": 30,
            "predicted_cost": 1500.0,
            "source": "demo-factory",
        }

    payload = forecasts.get_or_set(org_id, _build, horizon_days=30)
    pubsub.publish_forecast_ready(str(org_id), horizon_days=30)
    return {"forecast": payload, "ttl": settings.CACHE_FORECAST_TTL}


@router.post("/pubsub/publish")
def pubsub_publish(
    payload: PubSubPublishRequest,
    current_user: CurrentUser,
    pubsub: PubSubService = Depends(get_pubsub_service),
) -> dict[str, Any]:
    """Publish a message to a Redis channel."""
    _ = current_user
    receivers = pubsub.publish(payload.channel, payload.message)
    return {"channel": payload.channel, "receivers": receivers}
