"""
Agent conversation memory.
Short-term: in-memory ring buffer per agent session.
Long-term: file-based JSON persistence across restarts.
"""

import asyncio
import json
import logging
from collections import deque
from pathlib import Path
from typing import Any

import aiofiles

import config

logger = logging.getLogger("memory")


class ShortTermMemory:
    """
    Rolling in-memory buffer of recent messages for an agent.
    When the buffer exceeds `max_messages`, the oldest are dropped.
    """

    def __init__(self, agent_name: str, max_messages: int = config.MAX_HISTORY_MESSAGES) -> None:
        self.agent_name = agent_name
        self.max_messages = max_messages
        self._messages: deque[dict] = deque(maxlen=max_messages)

    def add(self, role: str, content: str) -> None:
        self._messages.append({"role": role, "content": content})

    def get_messages(self) -> list[dict]:
        return list(self._messages)

    def clear(self) -> None:
        self._messages.clear()

    def __len__(self) -> int:
        return len(self._messages)


class LongTermMemory:
    """
    File-based key-value memory that persists across restarts.
    Stored as JSON in `memory/data/<agent_name>.json`.
    """

    def __init__(self, agent_name: str) -> None:
        self.agent_name = agent_name
        self._path = Path(config.MEMORY_DIR) / f"{agent_name}.json"
        self._data: dict[str, Any] = {}
        self._lock = asyncio.Lock()

    async def load(self) -> None:
        """Load memory from disk."""
        if self._path.exists():
            try:
                async with aiofiles.open(self._path, "r", encoding="utf-8") as f:
                    content = await f.read()
                    self._data = json.loads(content)
                logger.debug("Loaded long-term memory for %s", self.agent_name)
            except Exception as e:
                logger.warning("Failed to load memory for %s: %s", self.agent_name, e)
                self._data = {}

    async def save(self) -> None:
        """Persist current memory to disk."""
        async with self._lock:
            try:
                async with aiofiles.open(self._path, "w", encoding="utf-8") as f:
                    await f.write(json.dumps(self._data, indent=2, default=str))
            except Exception as e:
                logger.error("Failed to save memory for %s: %s", self.agent_name, e)

    async def set(self, key: str, value: Any) -> None:
        async with self._lock:
            self._data[key] = value
        await self.save()

    async def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    async def delete(self, key: str) -> None:
        async with self._lock:
            self._data.pop(key, None)
        await self.save()

    def all(self) -> dict:
        return dict(self._data)
