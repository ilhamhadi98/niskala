"""
Async in-memory publish/subscribe event bus.
Agents communicate exclusively through this bus via named channels.
Optional Redis backend can be enabled via config.
"""

import asyncio
import logging
from collections import defaultdict
from typing import Any, Callable, Coroutine

logger = logging.getLogger("event_bus")


class EventBus:
    """
    Lightweight async pub/sub event bus.

    Agents subscribe to channels with async callbacks.
    Publishers send messages to channels, all subscribers are notified concurrently.
    """

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Callable]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def subscribe(self, channel: str, callback: Callable[..., Coroutine]) -> None:
        """Register an async callback for a channel."""
        async with self._lock:
            self._subscribers[channel].append(callback)
        logger.debug("Subscribed to channel: %s", channel)

    async def unsubscribe(self, channel: str, callback: Callable) -> None:
        """Remove a callback from a channel."""
        async with self._lock:
            self._subscribers[channel] = [
                cb for cb in self._subscribers[channel] if cb != callback
            ]

    async def publish(self, channel: str, data: Any = None) -> None:
        """Publish data to a channel. All subscribers are notified concurrently."""
        async with self._lock:
            callbacks = list(self._subscribers.get(channel, []))

        if not callbacks:
            logger.debug("No subscribers for channel: %s", channel)
            return

        tasks = [asyncio.create_task(cb(data)) for cb in callbacks]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, Exception):
                logger.error("Subscriber error on channel '%s': %s", channel, result)

    def list_channels(self) -> list[str]:
        """Return all channels that have active subscribers."""
        return list(self._subscribers.keys())


# --- Global singleton ---
_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    """Return the global EventBus singleton."""
    global _bus
    if _bus is None:
        _bus = EventBus()
    return _bus
