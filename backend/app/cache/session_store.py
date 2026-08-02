"""Redis-backed session storage."""

from __future__ import annotations

import secrets
from typing import Any
from uuid import UUID

from redis import Redis

from app.cache.cache_service import CacheService
from app.cache.keys import SESSION_TTL, session_key
from app.cache.redis_client import get_session_redis


class SessionStore:
    """
    Server-side session store.

    Useful for ephemeral UI state, CSRF bindings, or secondary session
    metadata alongside JWT auth. Values are JSON-serialized with TTL.
    """

    def __init__(
        self,
        client: Redis | None = None,
        *,
        default_ttl: int = SESSION_TTL,
    ) -> None:
        self._cache = CacheService(
            client or get_session_redis(),
            default_ttl=default_ttl,
            key_prefix_builder=lambda *parts: session_key(str(parts[0])),
        )
        self._default_ttl = default_ttl

    def create(
        self,
        data: dict[str, Any],
        *,
        session_id: str | None = None,
        ttl: int | None = None,
        user_id: UUID | str | None = None,
    ) -> str:
        """Create a session and return its id."""
        sid = session_id or secrets.token_urlsafe(32)
        payload = {**data}
        if user_id is not None:
            payload["user_id"] = str(user_id)
        self._cache.set(session_key(sid), payload, ttl=ttl)
        return sid

    def get(self, session_id: str) -> dict[str, Any] | None:
        """Fetch session payload or None if missing/expired."""
        value = self._cache.get(session_key(session_id))
        return value if isinstance(value, dict) else None

    def set(
        self,
        session_id: str,
        data: dict[str, Any],
        *,
        ttl: int | None = None,
    ) -> bool:
        """Overwrite session data (refreshes TTL)."""
        return self._cache.set(session_key(session_id), data, ttl=ttl)

    def touch(self, session_id: str, *, ttl: int | None = None) -> bool:
        """Extend session TTL without changing payload."""
        data = self.get(session_id)
        if data is None:
            return False
        return self.set(session_id, data, ttl=ttl if ttl is not None else self._default_ttl)

    def delete(self, session_id: str) -> bool:
        """Destroy a session."""
        return self._cache.delete(session_key(session_id)) > 0

    def exists(self, session_id: str) -> bool:
        return self._cache.exists(session_key(session_id))
