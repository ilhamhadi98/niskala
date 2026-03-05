"""
Tests for the ToolRegistry and AgentRegistry.
"""

import pytest
from core.registry import ToolRegistry, AgentRegistry


class MockTool:
    name = "mock_tool"
    description = "A mock tool for testing."

    async def execute(self, **kwargs):
        return "mock_result"


class MockAgent:
    name = "mock_agent"


def test_tool_registry_register_and_get():
    reg = ToolRegistry()
    tool = MockTool()
    reg.register(tool)
    assert reg.get("mock_tool") is tool


def test_tool_registry_list():
    reg = ToolRegistry()
    reg.register(MockTool())
    tools = reg.list_tools()
    assert any(t["name"] == "mock_tool" for t in tools)


def test_tool_registry_missing():
    reg = ToolRegistry()
    assert reg.get("nonexistent") is None


def test_agent_registry_register_and_get():
    reg = AgentRegistry()
    agent = MockAgent()
    reg.register(agent)
    assert reg.get("mock_agent") is agent


def test_agent_registry_list():
    reg = AgentRegistry()
    reg.register(MockAgent())
    assert "mock_agent" in reg.list_agents()
