"""
Filesystem Tool — read, write, list, and delete files in the sandboxed workspace.
"""

import logging
from pathlib import Path

import aiofiles

import config

logger = logging.getLogger("tool.filesystem")


class FilesystemTool:
    name = "filesystem"
    description = (
        "Read, write, list, or delete files in the workspace. "
        "Actions: read, write, list, delete. Provide 'action' and 'path' args."
    )

    def __init__(self) -> None:
        self._sandbox = Path(config.SANDBOX_DIR)

    def _safe_path(self, path: str) -> Path:
        """Resolve path and ensure it stays within the sandbox."""
        resolved = (self._sandbox / path).resolve()
        if not str(resolved).startswith(str(self._sandbox.resolve())):
            raise PermissionError(f"Access denied: path escapes sandbox ({path})")
        return resolved

    async def execute(
        self,
        action: str = "list",
        path: str = ".",
        content: str = "",
    ) -> str:
        """
        Args:
            action: One of 'read', 'write', 'list', 'delete'.
            path: Relative path within the workspace.
            content: Content to write (only for 'write' action).
        """
        try:
            safe = self._safe_path(path)
        except PermissionError as e:
            return f"Error: {e}"

        if action == "list":
            return await self._list(safe)
        elif action == "read":
            return await self._read(safe)
        elif action == "write":
            return await self._write(safe, content)
        elif action == "delete":
            return await self._delete(safe)
        else:
            return f"Error: unknown action '{action}'. Use: read, write, list, delete."

    async def _list(self, path: Path) -> str:
        if path.is_dir():
            items = sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name))
            lines = []
            for item in items:
                tag = "📄" if item.is_file() else "📁"
                size = f" ({item.stat().st_size}B)" if item.is_file() else ""
                lines.append(f"{tag} {item.name}{size}")
            return "\n".join(lines) if lines else "(empty directory)"
        else:
            return f"Error: '{path}' is not a directory."

    async def _read(self, path: Path) -> str:
        if not path.exists():
            return f"Error: file not found: {path.name}"
        async with aiofiles.open(path, "r", encoding="utf-8", errors="replace") as f:
            return await f.read()

    async def _write(self, path: Path, content: str) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(path, "w", encoding="utf-8") as f:
            await f.write(content)
        return f"Written {len(content)} characters to {path.name}"

    async def _delete(self, path: Path) -> str:
        if not path.exists():
            return f"Error: path not found: {path.name}"
        if path.is_file():
            path.unlink()
            return f"Deleted file: {path.name}"
        elif path.is_dir():
            import shutil
            shutil.rmtree(path)
            return f"Deleted directory: {path.name}"
        return "Error: unexpected path type."
