"""
Coding Tool — generates code using Ollama then executes it in the sandbox.
"""

import logging
import time
from pathlib import Path

import config
from core.ollama_client import get_ollama_client
from tools.bash_tool import BashTool

logger = logging.getLogger("tool.coding")

CODING_PROMPT = """Write Python code to accomplish the following task.
Output ONLY the raw Python code, no explanations, no markdown code fences.

Task: {task}
"""


class CodingTool:
    name = "coding"
    description = (
        "Generate Python code for a task and execute it. "
        "Provide 'task' describing what the code should do."
    )

    def __init__(self) -> None:
        self._ollama = get_ollama_client()
        self._bash = BashTool()

    async def execute(self, task: str = "") -> str:
        if not task:
            return "Error: no task provided."

        logger.info("Coding tool: %s", task)

        # 1. Generate code
        messages = [{"role": "user", "content": CODING_PROMPT.format(task=task)}]
        try:
            code = await self._ollama.chat(messages)
        except Exception as e:
            return f"Error generating code: {e}"

        # Strip markdown fences if present
        import re
        code = re.sub(r"^```[a-z]*\n", "", code.strip())
        code = re.sub(r"\n```$", "", code)
        code = code.strip()

        # 2. Save code to a temp file in workspace
        filename = f"_generated_{int(time.time())}.py"
        filepath = Path(config.SANDBOX_DIR) / filename
        filepath.write_text(code, encoding="utf-8")

        # 3. Execute it
        result = await self._bash.execute(f"python {filename}")

        return f"Generated code:\n```python\n{code}\n```\n\nExecution result:\n{result}"
