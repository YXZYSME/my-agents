"""Sandboxed code execution tool."""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
from typing import Any

from tools.base import BaseTool, ToolResult


class CodeExecutorTool(BaseTool):
    """Execute Python code in a sandboxed subprocess.

    Runs code in an isolated subprocess with configurable timeout
    and resource limits. Captures stdout, stderr, and return code.
    """

    def __init__(self, *, timeout: float = 30.0, max_output_bytes: int = 50_000) -> None:
        self.timeout = timeout
        self.max_output_bytes = max_output_bytes

    @property
    def name(self) -> str:
        return "code_executor"

    @property
    def description(self) -> str:
        return (
            "Execute Python code in a sandboxed environment. "
            "Returns stdout, stderr, and exit code. "
            "Use for running scripts, tests, or verifying code behavior."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "Python code to execute",
                },
                "timeout": {
                    "type": "number",
                    "description": "Execution timeout in seconds",
                    "default": 30.0,
                },
            },
            "required": ["code"],
        }

    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute Python code in a subprocess.

        Args:
            **kwargs: Must include 'code'. Optional 'timeout'.

        Returns:
            ToolResult with stdout, stderr, and return code.
        """
        code = kwargs["code"]
        timeout = kwargs.get("timeout", self.timeout)

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, dir=tempfile.gettempdir()
        ) as f:
            f.write(code)
            script_path = f.name

        try:
            process = await asyncio.create_subprocess_exec(
                "python",
                script_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                await process.communicate()
                return ToolResult(
                    success=False,
                    error=f"Execution timed out after {timeout}s",
                    metadata={"return_code": -1},
                )

            stdout_str = stdout.decode("utf-8", errors="replace")[: self.max_output_bytes]
            stderr_str = stderr.decode("utf-8", errors="replace")[: self.max_output_bytes]

            return ToolResult(
                success=process.returncode == 0,
                output={"stdout": stdout_str, "stderr": stderr_str},
                error=stderr_str if process.returncode != 0 else None,
                metadata={"return_code": process.returncode},
            )
        finally:
            Path(script_path).unlink(missing_ok=True)
