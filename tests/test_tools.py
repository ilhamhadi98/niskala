"""
Tests for the filesystem tool (sandboxed I/O).
"""

import asyncio
import pytest
import tempfile
import sys
from pathlib import Path


@pytest.fixture
def tmp_sandbox(tmp_path, monkeypatch):
    """Override SANDBOX_DIR with a temp directory."""
    import config
    monkeypatch.setattr(config, "SANDBOX_DIR", str(tmp_path))
    return tmp_path


@pytest.mark.asyncio
async def test_write_and_read(tmp_sandbox):
    from tools.filesystem_tool import FilesystemTool
    tool = FilesystemTool()

    write_result = await tool.execute(action="write", path="hello.txt", content="Hello World")
    assert "Written" in write_result

    read_result = await tool.execute(action="read", path="hello.txt")
    assert read_result == "Hello World"


@pytest.mark.asyncio
async def test_list(tmp_sandbox):
    from tools.filesystem_tool import FilesystemTool
    tool = FilesystemTool()
    (tmp_sandbox / "a.txt").write_text("a")
    (tmp_sandbox / "b.txt").write_text("b")

    result = await tool.execute(action="list", path=".")
    assert "a.txt" in result
    assert "b.txt" in result


@pytest.mark.asyncio
async def test_sandbox_escape(tmp_sandbox):
    from tools.filesystem_tool import FilesystemTool
    tool = FilesystemTool()
    result = await tool.execute(action="read", path="../../etc/passwd")
    assert "Error" in result


@pytest.mark.asyncio
async def test_delete(tmp_sandbox):
    from tools.filesystem_tool import FilesystemTool
    tool = FilesystemTool()
    (tmp_sandbox / "del.txt").write_text("bye")

    result = await tool.execute(action="delete", path="del.txt")
    assert "Deleted" in result
    assert not (tmp_sandbox / "del.txt").exists()


@pytest.mark.asyncio
async def test_read_missing(tmp_sandbox):
    from tools.filesystem_tool import FilesystemTool
    tool = FilesystemTool()
    result = await tool.execute(action="read", path="missing.txt")
    assert "Error" in result
