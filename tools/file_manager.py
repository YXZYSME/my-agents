"""File management tool for reading, writing, and searching files."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from tools.base import BaseTool, ToolResult


class FileManagerTool(BaseTool):
    """File system operations for agents.

    Provides safe file read, write, and search operations with
    path validation and size limits.
    """

    def __init__(
        self,
        *,
        workspace_root: str | Path = ".",
        max_file_size_kb: int = 500,
    ) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.max_file_size_bytes = max_file_size_kb * 1024

    @property
    def name(self) -> str:
        return "file_manager"

    @property
    def description(self) -> str:
        return (
            "Read, write, and search files in the workspace. "
            "Supports reading file contents, writing new files, "
            "and searching for files by name or content pattern."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["read", "write", "search"],
                    "description": "The file operation to perform",
                },
                "path": {
                    "type": "string",
                    "description": "File path (relative to workspace root)",
                },
                "content": {
                    "type": "string",
                    "description": "Content to write (for 'write' action)",
                },
                "pattern": {
                    "type": "string",
                    "description": "Search pattern (glob for files, regex for content)",
                },
            },
            "required": ["action"],
        }

    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute a file operation.

        Args:
            **kwargs: Must include 'action'. Other params depend on action.

        Returns:
            ToolResult with file contents, write confirmation, or search results.
        """
        action = kwargs["action"]

        if action == "read":
            return await self._read(kwargs.get("path", ""))
        elif action == "write":
            return await self._write(kwargs.get("path", ""), kwargs.get("content", ""))
        elif action == "search":
            return await self._search(kwargs.get("path", "."), kwargs.get("pattern", "*"))
        else:
            return ToolResult(success=False, error=f"Unknown action: {action}")

    async def _read(self, path: str) -> ToolResult:
        """Read a file's contents."""
        file_path = self._resolve_path(path)
        if not file_path:
            return ToolResult(success=False, error=f"Path outside workspace: {path}")
        if not file_path.exists():
            return ToolResult(success=False, error=f"File not found: {path}")
        if file_path.stat().st_size > self.max_file_size_bytes:
            return ToolResult(success=False, error=f"File too large: {path}")

        content = file_path.read_text(encoding="utf-8")
        return ToolResult(success=True, output=content)

    async def _write(self, path: str, content: str) -> ToolResult:
        """Write content to a file."""
        file_path = self._resolve_path(path)
        if not file_path:
            return ToolResult(success=False, error=f"Path outside workspace: {path}")

        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        return ToolResult(success=True, output=f"Written to {path}")

    async def _search(self, path: str, pattern: str) -> ToolResult:
        """Search files by glob pattern or content regex."""
        search_root = self._resolve_path(path)
        if not search_root:
            return ToolResult(success=False, error=f"Path outside workspace: {path}")
        if not search_root.is_dir():
            return ToolResult(success=False, error=f"Not a directory: {path}")

        matches = []
        for file_path in search_root.rglob("*.py"):
            if not file_path.is_file():
                continue
            try:
                content = file_path.read_text(encoding="utf-8")
                if re.search(pattern, content):
                    rel_path = file_path.relative_to(self.workspace_root)
                    matches.append(str(rel_path))
            except (UnicodeDecodeError, re.error):
                continue

        return ToolResult(success=True, output=matches)

    def _resolve_path(self, path: str) -> Path | None:
        """Resolve a path and validate it's within the workspace.

        Args:
            path: Relative path string.

        Returns:
            Resolved Path if valid, None if outside workspace.
        """
        resolved = (self.workspace_root / path).resolve()
        if not str(resolved).startswith(str(self.workspace_root)):
            return None
        return resolved
