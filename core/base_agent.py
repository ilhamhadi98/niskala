"""
Abstract base class for all AI Robot agents.
Each agent is an independent async task that subscribes to events and publishes results.
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any

from core.event_bus import EventBus, get_event_bus


class BaseAgent(ABC):
    """
    All agents inherit from BaseAgent.

    Lifecycle:
        start() → runs the agent loop
        stop()  → signals graceful shutdown

    Communication:
        subscribe(channel) → listen for events
        publish(channel, data) → emit events
    """

    def __init__(self, name: str, event_bus: EventBus | None = None) -> None:
        self.name = name
        self.bus = event_bus or get_event_bus()
        self._running = False
        self._tasks: list[asyncio.Task] = []
        self.logger = logging.getLogger(f"agent.{name}")

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Start the agent. Calls setup() then runs the agent loop."""
        self._running = True
        self.logger.info("Starting agent: %s", self.name)
        await self.setup()
        task = asyncio.create_task(self._run_loop(), name=self.name)
        self._tasks.append(task)

    async def stop(self) -> None:
        """Signal the agent to stop and cancel its tasks."""
        self._running = False
        self.logger.info("Stopping agent: %s", self.name)
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        await self.teardown()

    # ------------------------------------------------------------------
    # To be overridden by subclasses
    # ------------------------------------------------------------------

    async def setup(self) -> None:
        """Called once when the agent starts. Subscribe to events here."""

    async def teardown(self) -> None:
        """Called when the agent stops. Clean up resources here."""

    @abstractmethod
    async def _run_loop(self) -> None:
        """The main agent loop. Must be implemented by each agent."""

    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------

    async def subscribe(self, channel: str, callback) -> None:
        await self.bus.subscribe(channel, callback)

    async def publish(self, channel: str, data: Any = None) -> None:
        await self.bus.publish(channel, data)

    def is_running(self) -> bool:
        return self._running
