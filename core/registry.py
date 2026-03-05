"""
Agent and Tool registries.
Provides central lookup for all registered agents and tools.
"""

import logging
from typing import Any

logger = logging.getLogger("registry")


class ToolRegistry:
    """Registry for all available tools."""

    def __init__(self) -> None:
        self._tools: dict[str, Any] = {}

    def register(self, tool) -> None:
        """Register a tool instance."""
        self._tools[tool.name] = tool
        logger.info("Registered tool: %s", tool.name)

    def get(self, name: str) -> Any | None:
        """Retrieve a tool by name."""
        return self._tools.get(name)

    def list_tools(self) -> list[dict]:
        """Return metadata for all registered tools."""
        return [
            {"name": t.name, "description": t.description}
            for t in self._tools.values()
        ]

    def all(self) -> dict[str, Any]:
        return dict(self._tools)


class AgentRegistry:
    """Registry for all active agents."""

    def __init__(self) -> None:
        self._agents: dict[str, Any] = {}

    def register(self, agent) -> None:
        self._agents[agent.name] = agent
        logger.info("Registered agent: %s", agent.name)

    def get(self, name: str) -> Any | None:
        return self._agents.get(name)

    def list_agents(self) -> list[str]:
        return list(self._agents.keys())

    def all(self) -> dict[str, Any]:
        return dict(self._agents)


# --- Global singletons ---
_tool_registry: ToolRegistry | None = None
_agent_registry: AgentRegistry | None = None


def get_tool_registry() -> ToolRegistry:
    global _tool_registry
    if _tool_registry is None:
        _tool_registry = ToolRegistry()
    return _tool_registry


def get_agent_registry() -> AgentRegistry:
    global _agent_registry
    if _agent_registry is None:
        _agent_registry = AgentRegistry()
    return _agent_registry
