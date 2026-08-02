"""
Redis connection factory.

Provides pooled clients for cache, sessions, and (optionally) dedicated DBs.
Celery uses Redis URL strings rather than these clients.
"""

from __future__ import annotations

from functools import lru_cache

import redis
from redis import ConnectionPool, Redis

from app.cache.keys import RedisDB
from app.core.config import settings
from app.core.logging import get_logger
from app.core.retry import retry_call

logger = get_logger(__name__)

_pools: dict[int, ConnectionPool] = {}
_clients: dict[int, Redis] = {}


def _build_pool(db: int) -> ConnectionPool:
    return ConnectionPool(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        db=db,
        password=settings.REDIS_PASSWORD,
        decode_responses=True,
        socket_connect_timeout=settings.REDIS_SOCKET_TIMEOUT,
        socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
        retry_on_timeout=settings.REDIS_RETRY_ON_TIMEOUT,
        health_check_interval=30,
        max_connections=settings.REDIS_POOL_MAX_CONNECTIONS,
        protocol=2,  # RESP2 — compatible with Redis 3.x (Windows) and 7.x
    )


def _build_client(db: int) -> Redis:
    """Create a Redis client for the given logical database."""
    if db not in _pools:
        _pools[db] = _build_pool(db)
    return Redis(connection_pool=_pools[db])


def get_redis_client(db: int | RedisDB | None = None) -> Redis:
    """
    Return a shared Redis client for the requested DB.

    Defaults to the application cache database.
    """
    target_db = int(settings.REDIS_DB if db is None else db)
    if target_db not in _clients:
        _clients[target_db] = _build_client(target_db)
        logger.info(
            "Redis client initialized",
            extra={
                "host": settings.REDIS_HOST,
                "port": settings.REDIS_PORT,
                "db": target_db,
                "pool_max": settings.REDIS_POOL_MAX_CONNECTIONS,
            },
        )
    return _clients[target_db]


def get_cache_redis() -> Redis:
    """Redis client for general / dashboard / forecast caching."""
    return get_redis_client(settings.REDIS_CACHE_DB)


def get_session_redis() -> Redis:
    """Redis client for session storage."""
    return get_redis_client(settings.REDIS_SESSION_DB)


def check_redis_connection(db: int | RedisDB | None = None) -> bool:
    """Return True if Redis responds to PING on the given DB (with retry)."""
    try:

        def _ping() -> bool:
            return bool(get_redis_client(db).ping())

        return bool(
            retry_call(
                _ping,
                retries=settings.RETRY_MAX_ATTEMPTS,
                retry_exceptions=(redis.RedisError, ConnectionError, TimeoutError, OSError),
            )
        )
    except redis.RedisError as exc:
        logger.warning("Redis health check failed: %s", exc)
        return False


def close_redis_clients() -> None:
    """Close all cached Redis connections (used on shutdown / tests)."""
    for client in _clients.values():
        try:
            client.close()
        except redis.RedisError:
            pass
    _clients.clear()
    for pool in _pools.values():
        try:
            pool.disconnect()
        except Exception:  # noqa: BLE001
            pass
    _pools.clear()


@lru_cache
def redis_url_for_db(db: int) -> str:
    """Build a redis:// URL for Celery or external tools."""
    auth = f":{settings.REDIS_PASSWORD}@" if settings.REDIS_PASSWORD else ""
    return f"redis://{auth}{settings.REDIS_HOST}:{settings.REDIS_PORT}/{db}"
