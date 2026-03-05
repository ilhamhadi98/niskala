"""
Bash Tool — executes sandboxed shell commands with a timeout.
"""

import asyncio
import logging

import config

logger = logging.getLogger("tool.bash")


class BashTool:
    name = "bash"
    description = "Execute a bash/shell command and return stdout and stderr. Use for system tasks."

    async def execute(self, command: str = "") -> str:
        """
        Run a shell command inside the workspace sandbox directory.

        Args:
            command: The shell command to execute.

        Returns:
            Combined stdout + stderr as a string.
        """
        if not command:
            return "Error: no command provided."

        logger.info("Bash: %s", command)

        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=config.SANDBOX_DIR,
            )
            try:
                stdout, stderr = await asyncio.wait_for(
                    proc.communicate(), timeout=config.BASH_TIMEOUT
                )
            except asyncio.TimeoutError:
                proc.kill()
                return f"Error: command timed out after {config.BASH_TIMEOUT}s"

            out = stdout.decode(errors="replace").strip()
            err = stderr.decode(errors="replace").strip()

            if err and not out:
                return f"STDERR:\n{err}"
            if err:
                return f"STDOUT:\n{out}\n\nSTDERR:\n{err}"
            return out or "(no output)"

        except Exception as e:
            logger.error("Bash execution error: %s", e)
            return f"Error: {e}"
