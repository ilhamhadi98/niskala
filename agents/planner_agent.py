"""
Planner Agent — the AI reasoning core.
Receives user requests, uses Ollama to produce a plan (tool call or direct reply),
then dispatches to the Tool Executor or returns a direct answer.

Memory: loads long-term memories and injects them into every system prompt so
        the LLM is aware of what it knows and can use the 'memory' tool to save/recall.
"""

import asyncio
import json
import logging
import re

from core.base_agent import BaseAgent
from core.memory import LongTermMemory
from core.ollama_client import get_ollama_client
from core.registry import get_tool_registry

logger = logging.getLogger("agent.planner")

SYSTEM_PROMPT = """You are the Planner Agent of an AI Robot System running on a physical/virtual robot.

You have PERSISTENT LONG-TERM MEMORY. You can save and recall facts between sessions using the 'memory' tool.

Current memories you have stored:
{memories}

Available tools:
{tool_list}

RULES:
1. If the user asks you to remember something → use the 'memory' tool with action='save'.
2. If you need to recall something → use the 'memory' tool with action='recall'.
3. If the user asks what you know/remember → use the 'memory' tool with action='list'.
4. For all other tasks, use the appropriate tool or reply directly.

You MUST respond with ONLY a valid JSON object — no extra text, no markdown fences.

To call a tool:
{{"action": "tool", "tool": "<tool_name>", "args": {{"key": "value"}}}}

To reply directly:
{{"action": "reply", "content": "<your answer>"}}
"""


class PlannerAgent(BaseAgent):
    """
    Reasoning engine. Uses Ollama to select an action (tool call or direct reply).

    Subscribes to:
        planner.request     — {session_id, content, history, source}
        tool.result         — {session_id, tool, result, error}

    Publishes to:
        tool.execute        — {session_id, tool_name, args, source}
        planner.response    — {session_id, content, source}
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(name="planner", **kwargs)
        self._ollama = get_ollama_client()
        self._pending: dict[str, dict] = {}
        self._ltm = LongTermMemory("robot")

    async def setup(self) -> None:
        # Load persisted memories on startup
        await self._ltm.load()
        mem_count = len(self._ltm.all())
        logger.info("PlannerAgent loaded %d long-term memories.", mem_count)

        await self.subscribe("planner.request", self._handle_request)
        await self.subscribe("tool.result", self._handle_tool_result)
        logger.info("PlannerAgent ready.")

    async def _run_loop(self) -> None:
        while self._running:
            await asyncio.sleep(1.0)

    async def _handle_request(self, data: dict) -> None:
        session_id = data.get("session_id", "default")
        content = data.get("content", "")
        history = data.get("history", [])
        source = data.get("source", "chat")

        self._pending[session_id] = {"source": source, "content": content}

        # Build tool list
        tools = get_tool_registry().list_tools()
        tool_list_str = "\n".join(
            f"- {t['name']}: {t['description']}" for t in tools
        ) or "(no tools registered)"

        # Build memory context string
        memories = self._ltm.all()
        if memories:
            mem_str = "\n".join(f"  • {k}: {v}" for k, v in memories.items())
        else:
            mem_str = "  (none yet — use the memory tool to save facts)"

        system = SYSTEM_PROMPT.format(
            tool_list=tool_list_str,
            memories=mem_str,
        )
        messages = [{"role": "system", "content": system}] + history

        try:
            raw = await self._ollama.chat(messages)
            plan = self._parse_plan(raw)
        except Exception as e:
            logger.error("Planner LLM error: %s", e)
            await self.publish("planner.response", {
                "session_id": session_id,
                "content": f"Sorry, I encountered an error: {e}",
                "source": source,
            })
            return

        if plan.get("action") == "tool":
            logger.info("Plan: call tool '%s'", plan.get("tool"))
            await self.publish("tool.execute", {
                "session_id": session_id,
                "tool_name": plan.get("tool"),
                "args": plan.get("args", {}),
                "source": source,
            })
        else:
            reply = plan.get("content", raw)
            await self.publish("planner.response", {
                "session_id": session_id,
                "content": reply,
                "source": source,
            })

    async def _handle_tool_result(self, data: dict) -> None:
        """Receive tool result, refresh memory cache if memory tool was used, then reply."""
        session_id = data.get("session_id", "default")
        tool = data.get("tool", "")
        result = data.get("result", "")
        error = data.get("error")
        source = self._pending.get(session_id, {}).get("source", "chat")

        # If the memory tool ran, reload the cache so the next prompt is up to date
        if tool == "memory" and not error:
            await self._ltm.load()

        if error:
            reply = f"Tool '{tool}' failed: {error}"
        else:
            reply = f"{result}" if tool == "memory" else f"Tool '{tool}' result:\n{result}"

        await self.publish("planner.response", {
            "session_id": session_id,
            "content": reply,
            "source": source,
        })

    def _parse_plan(self, raw: str) -> dict:
        """Extract JSON plan from Ollama response, with multiple fallbacks."""
        raw = raw.strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        return {"action": "reply", "content": raw}

    async def teardown(self) -> None:
        logger.info("PlannerAgent stopped.")
