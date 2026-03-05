"""
Tests for the async event bus.
"""

import asyncio
import pytest
from core.event_bus import EventBus


@pytest.mark.asyncio
async def test_publish_subscribe():
    """A subscriber should receive messages published to its channel."""
    bus = EventBus()
    received = []

    async def handler(data):
        received.append(data)

    await bus.subscribe("test.channel", handler)
    await bus.publish("test.channel", {"msg": "hello"})

    assert len(received) == 1
    assert received[0]["msg"] == "hello"


@pytest.mark.asyncio
async def test_multiple_subscribers():
    """All subscribers to a channel should be notified."""
    bus = EventBus()
    results = []

    async def handler_a(data):
        results.append("a")

    async def handler_b(data):
        results.append("b")

    await bus.subscribe("multi", handler_a)
    await bus.subscribe("multi", handler_b)
    await bus.publish("multi", {})

    assert "a" in results
    assert "b" in results


@pytest.mark.asyncio
async def test_no_subscribers():
    """Publishing to a channel with no subscribers should not raise."""
    bus = EventBus()
    await bus.publish("empty.channel", {"data": 1})  # Should not raise


@pytest.mark.asyncio
async def test_unsubscribe():
    """Unsubscribed handler should not receive further messages."""
    bus = EventBus()
    received = []

    async def handler(data):
        received.append(data)

    await bus.subscribe("ch", handler)
    await bus.unsubscribe("ch", handler)
    await bus.publish("ch", {"x": 1})

    assert len(received) == 0


@pytest.mark.asyncio
async def test_list_channels():
    """list_channels should return channels with active subscribers."""
    bus = EventBus()

    async def noop(data): pass

    await bus.subscribe("alpha", noop)
    await bus.subscribe("beta", noop)
    channels = bus.list_channels()
    assert "alpha" in channels
    assert "beta" in channels
