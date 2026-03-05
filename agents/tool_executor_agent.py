"""
Tool Executor Agent — dispatches tool invocations requested by the Planner.
"""

import asyncio
import logging

from core.base_agent import BaseAgent
from core.registry import get_tool_registry

logger = logging.getLogger("agent.tool_executor")


class ToolExecutorAgent(BaseAgent):
    """
    Receives tool.execute events and runs the appropriate tool.

    Subscribes to:
        tool.execute        — {session_id, tool_name, args, source}

    Publishes to:
        tool.result         — {session_id, tool, result, error}
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(name="tool_executor", **kwargs)

    async def setup(self) -> None:
        await self.subscribe("tool.execute", self._handle_execute)
        logger.info("ToolExecutorAgent ready.")

    async def _run_loop(self) -> None:
        while self._running:
            await asyncio.sleep(1.0)

    async def _handle_execute(self, data: dict) -> None:
        session_id = data.get("session_id", "default")
        tool_name = data.get("tool_name", "")
        args = data.get("args", {})

        registry = get_tool_registry()
        tool = registry.get(tool_name)

        if tool is None:
            logger.warning("Unknown tool requested: %s", tool_name)
            await self.publish("tool.result", {
                "session_id": session_id,
                "tool": tool_name,
                "result": None,
                "error": f"Tool '{tool_name}' not found in registry.",
            })
            return

        logger.info("Executing tool: %s with args: %s", tool_name, args)
        try:
            result = await tool.execute(**args)
            await self.publish("tool.result", {
                "session_id": session_id,
                "tool": tool_name,
                "result": result,
                "error": None,
            })
        except Exception as e:
            logger.error("Tool '%s' raised exception: %s", tool_name, e)
            await self.publish("tool.result", {
                "session_id": session_id,
                "tool": tool_name,
                "result": None,
                "error": str(e),
            })

    async def teardown(self) -> None:
        logger.info("ToolExecutorAgent stopped.")
