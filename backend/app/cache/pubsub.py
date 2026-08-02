"""Redis Pub/Sub helpers for real-time events."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from typing import Any

import redis
from redis import Redis

from app.cache.keys import (
    CHANNEL_ALERTS,
    CHANNEL_CACHE_INVALIDATE,
    CHANNEL_DASHBOARD_UPDATED,
    CHANNEL_FORECAST_READY,
)
from app.cache.redis_client import get_cache_redis
from app.core.logging import get_logger

logger = get_logger(__name__)


class PubSubService:
    """
    Thin wrapper over Redis Pub/Sub.

    Publishers (API / Celery workers) emit events; subscribers (WebSocket
    gateway later, or background listeners) consume them.
    """

    def __init__(self, client: Redis | None = None) -> None:
        self._client = client or get_cache_redis()

    def publish(self, channel: str, message: dict[str, Any] | str) -> int:
        """
        Publish a message to a channel.

        Returns the number of clients that received the message.
        """
        payload = message if isinstance(message, str) else json.dumps(message, default=str)
        try:
            receivers = int(self._client.publish(channel, payload))
            logger.debug("Published to %s (%s receivers)", channel, receivers)
            return receivers
        except redis.RedisError as exc:
            logger.warning("Pub/Sub publish failed on %s: %s", channel, exc)
            return 0

    def publish_dashboard_updated(self, organization_id: str, **extra: Any) -> int:
        return self.publish(
            CHANNEL_DASHBOARD_UPDATED,
            {"organization_id": organization_id, **extra},
        )

    def publish_forecast_ready(self, organization_id: str, **extra: Any) -> int:
        return self.publish(
            CHANNEL_FORECAST_READY,
            {"organization_id": organization_id, **extra},
        )

    def publish_alert(self, organization_id: str, **extra: Any) -> int:
        return self.publish(
            CHANNEL_ALERTS,
            {"organization_id": organization_id, **extra},
        )

    def publish_cache_invalidate(self, scope: str, organization_id: str | None = None) -> int:
        return self.publish(
            CHANNEL_CACHE_INVALIDATE,
            {"scope": scope, "organization_id": organization_id},
        )

    def subscribe(self, *channels: str) -> Iterator[dict[str, Any]]:
        """
        Blocking subscribe generator (for worker/listener processes).

        Yields dicts: ``{"channel": ..., "data": ...}``.
        """
        pubsub = self._client.pubsub(ignore_subscribe_messages=True)
        pubsub.subscribe(*channels)
        try:
            for message in pubsub.listen():
                if message is None or message.get("type") != "message":
                    continue
                data = message.get("data")
                parsed: Any = data
                if isinstance(data, str):
                    try:
                        parsed = json.loads(data)
                    except json.JSONDecodeError:
                        parsed = data
                yield {"channel": message.get("channel"), "data": parsed}
        finally:
            pubsub.close()

    def listen(
        self,
        *channels: str,
        handler: Callable[[str, Any], None],
    ) -> None:
        """Subscribe and invoke `handler(channel, data)` for each message."""
        for event in self.subscribe(*channels):
            handler(str(event["channel"]), event["data"])
