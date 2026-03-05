"""
Memory Tool — saves and retrieves facts from persistent long-term memory.

The AI robot can use this tool to remember things between sessions.
Facts are stored as key-value pairs in JSON files under memory/data/.
"""

import logging
from core.memory import LongTermMemory

logger = logging.getLogger("tool.memory")

# Singleton long-term memory store for the robot
_ltm = LongTermMemory("robot")
_ltm_loaded = False


async def _ensure_loaded():
    global _ltm_loaded
    if not _ltm_loaded:
        await _ltm.load()
        _ltm_loaded = True


class MemoryTool:
    name = "memory"
    description = (
        "Save or recall facts between sessions. "
        "Actions: 'save' (store a fact), 'recall' (retrieve a fact), 'list' (show all memories), 'forget' (delete a key). "
        "Provide 'action', 'key', and optionally 'value'."
    )

    async def execute(
        self,
        action: str = "list",
        key: str = "",
        value: str = "",
    ) -> str:
        """
        Args:
            action : save | recall | list | forget
            key    : name of the memory (e.g. "user_name", "preferred_language")
            value  : value to save (only for 'save' action)
        """
        await _ensure_loaded()

        action = action.lower().strip()

        if action == "save":
            if not key:
                return "Error: 'key' is required for save action."
            await _ltm.set(key, value)
            return f"✓ Remembered: {key} = {value!r}"

        elif action == "recall":
            if not key:
                return "Error: 'key' is required for recall action."
            val = await _ltm.get(key)
            if val is None:
                return f"I don't have any memory stored for '{key}'."
            return f"{key}: {val}"

        elif action == "list":
            all_mem = _ltm.all()
            if not all_mem:
                return "No memories stored yet."
            lines = [f"• {k}: {v}" for k, v in all_mem.items()]
            return "Stored memories:\n" + "\n".join(lines)

        elif action == "forget":
            if not key:
                return "Error: 'key' is required for forget action."
            await _ltm.delete(key)
            return f"Forgotten: '{key}'"

        else:
            return f"Unknown action '{action}'. Use: save, recall, list, forget."
