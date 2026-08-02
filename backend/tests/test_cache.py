"""Tests for Redis cache services."""

from __future__ import annotations

import time
import uuid

import pytest
from app.cache.cache_service import CacheService
from app.cache.dashboard_cache import DashboardCache
from app.cache.forecast_cache import ForecastCache
from app.cache.keys import CHANNEL_DASHBOARD_UPDATED, cache_key
from app.cache.pubsub import PubSubService
from app.cache.redis_client import check_redis_connection, close_redis_clients
from app.cache.session_store import SessionStore
from app.core.config import settings
from app.workers.celery_app import celery_app

pytestmark = pytest.mark.skipif(
    not check_redis_connection(settings.REDIS_CACHE_DB),
    reason="Redis is not available",
)


@pytest.fixture(autouse=True)
def _reset_clients() -> None:
    close_redis_clients()
    yield
    close_redis_clients()


def test_cache_set_get_ttl() -> None:
    cache = CacheService(default_ttl=2)
    key = cache_key("test", uuid.uuid4().hex)
    assert cache.set(key, {"hello": "world"}, ttl=2)
    assert cache.get(key) == {"hello": "world"}
    assert cache.ttl(key) > 0
    assert cache.exists(key)


def test_cache_get_or_set_and_expire() -> None:
    cache = CacheService(default_ttl=1)
    key = cache_key("test", "get-or-set", uuid.uuid4().hex)
    calls = {"n": 0}

    def factory() -> dict:
        calls["n"] += 1
        return {"n": calls["n"]}

    first = cache.get_or_set(key, factory, ttl=1)
    second = cache.get_or_set(key, factory, ttl=1)
    assert first == second == {"n": 1}
    assert calls["n"] == 1

    time.sleep(1.2)
    third = cache.get_or_set(key, factory, ttl=1)
    assert third == {"n": 2}


def test_session_store_roundtrip() -> None:
    store = SessionStore(default_ttl=60)
    sid = store.create({"theme": "dark"}, user_id=uuid.uuid4())
    data = store.get(sid)
    assert data is not None
    assert data["theme"] == "dark"
    assert store.delete(sid)
    assert store.get(sid) is None


def test_dashboard_and_forecast_cache() -> None:
    org_id = uuid.uuid4()
    dashboard = DashboardCache(default_ttl=60)
    forecast = ForecastCache(default_ttl=60)

    assert dashboard.set_summary(org_id, {"cost": 10})
    assert dashboard.get_summary(org_id) == {"cost": 10}
    assert dashboard.invalidate(org_id) >= 1
    assert dashboard.get_summary(org_id) is None

    assert forecast.set(org_id, {"predicted": 99}, horizon_days=30)
    assert forecast.get(org_id, horizon_days=30) == {"predicted": 99}
    assert forecast.invalidate(org_id) >= 1


def test_pubsub_publish() -> None:
    pubsub = PubSubService()
    # Zero receivers is fine when nobody is subscribed.
    assert pubsub.publish(CHANNEL_DASHBOARD_UPDATED, {"ok": True}) >= 0


def test_celery_uses_redis_urls() -> None:
    assert celery_app.conf.broker_url.startswith("redis://")
    assert celery_app.conf.result_backend.startswith("redis://")
    assert str(settings.REDIS_CELERY_BROKER_DB) in celery_app.conf.broker_url
    assert str(settings.REDIS_CELERY_BACKEND_DB) in celery_app.conf.result_backend
