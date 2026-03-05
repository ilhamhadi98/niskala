"""
Interaction Agent — handles user communication via chat and voice.
Receives user input, forwards to Planner, returns Planner response to user.
"""

import asyncio
import logging
from typing import Any

from core.base_agent import BaseAgent
from core.memory import ShortTermMemory

logger = logging.getLogger("agent.interaction")


class InteractionAgent(BaseAgent):
    """
    The user-facing agent.

    Subscribes to:
        user.input          — raw user message dict {source, content}
        planner.response    — planner reply to forward back to user

    Publishes to:
        planner.request     — sends {session_id, content, history}
        user.output         — sends {source, content} back to the interface
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(name="interaction", **kwargs)
        self._memory = ShortTermMemory("interaction")
        self._pending_responses: dict[str, asyncio.Future] = {}

    async def setup(self) -> None:
        await self.subscribe("user.input", self._handle_user_input)
        await self.subscribe("planner.response", self._handle_planner_response)
        logger.info("InteractionAgent ready.")

    async def _run_loop(self) -> None:
        """Interaction agent is event-driven; no polling loop needed."""
        while self._running:
            await asyncio.sleep(1.0)

    async def _handle_user_input(self, data: dict) -> None:
        """Receives user message, stores in memory, forwards to planner."""
        content = data.get("content", "").strip()
        source = data.get("source", "chat")
        session_id = data.get("session_id", "default")

        if not content:
            return

        self._memory.add("user", content)
        logger.info("[%s → bot] %s", source, content)

        await self.publish("planner.request", {
            "session_id": session_id,
            "content": content,
            "history": self._memory.get_messages(),
            "source": source,
        })

    async def _handle_planner_response(self, data: dict) -> None:
        """Receives planner reply and sends to user output."""
        content = data.get("content", "")
        source = data.get("source", "chat")
        session_id = data.get("session_id", "default")

        self._memory.add("assistant", content)
        logger.info("[bot → %s] %s", source, content[:80])

        await self.publish("user.output", {
            "session_id": session_id,
            "content": content,
            "source": source,
        })

    async def teardown(self) -> None:
        logger.info("InteractionAgent stopped.")
