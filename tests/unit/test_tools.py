"""Unit tests for the tools module (base, web_search, code_executor, file_manager)."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import pytest

from tools.base import BaseTool, ToolResult
from tools.code_executor import CodeExecutorTool
from tools.file_manager import FileManagerTool
from tools.web_search import WebSearchTool


# ---------------------------------------------------------------------------
# BaseTool — abstract contract
# ---------------------------------------------------------------------------


class TestBaseToolAbstract:
    """BaseTool must not be directly instantiable."""

    def test_cannot_instantiate_base_tool(self) -> None:
        with pytest.raises(TypeError):
            BaseTool()  # type: ignore[abstract]


# ---------------------------------------------------------------------------
# ToolResult
# ---------------------------------------------------------------------------


class TestToolResult:
    """Tests for the ToolResult pydantic model."""

    def test_success_result(self) -> None:
        result = ToolResult(success=True, output="data")
        assert result.success is True
        assert result.output == "data"
        assert result.error is None
        assert result.metadata == {}

    def test_failure_result(self) -> None:
        result = ToolResult(success=False, error="something went wrong")
        assert result.success is False
        assert result.output is None
        assert result.error == "something went wrong"

    def test_result_with_metadata(self) -> None:
        result = ToolResult(
            success=True,
            output=42,
            metadata={"return_code": 0},
        )
        assert result.metadata["return_code"] == 0


# ---------------------------------------------------------------------------
# WebSearchTool
# ---------------------------------------------------------------------------


class TestWebSearchTool:
    """Tests for WebSearchTool schema and basic properties."""

    def test_name(self) -> None:
        tool = WebSearchTool()
        assert tool.name == "web_search"

    def test_description_is_nonempty(self) -> None:
        tool = WebSearchTool()
        assert len(tool.description) > 0

    def test_parameters_schema(self) -> None:
        tool = WebSearchTool()
        params = tool.parameters
        assert params["type"] == "object"
        assert "query" in params["properties"]
        assert params["properties"]["query"]["type"] == "string"
        assert "query" in params["required"]

    def test_to_openai_schema(self) -> None:
        tool = WebSearchTool()
        schema = tool.to_openai_schema()
        assert schema["type"] == "function"
        assert schema["function"]["name"] == "web_search"
        assert "parameters" in schema["function"]
        assert schema["function"]["description"] == tool.description

    def test_to_langchain_schema(self) -> None:
        tool = WebSearchTool()
        schema = tool.to_langchain_schema()
        assert schema["name"] == "web_search"
        assert schema["description"] == tool.description
        assert schema["parameters"] == tool.parameters

    async def test_execute_without_api_key(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Without any API key set, execute should return an error ToolResult."""
        monkeypatch.delenv("TAVILY_API_KEY", raising=False)
        monkeypatch.delenv("SERPER_API_KEY", raising=False)
        tool = WebSearchTool()
        result = await tool.execute(query="test query")
        assert result.success is False
        assert "No search API key" in (result.error or "")


# ---------------------------------------------------------------------------
# CodeExecutorTool
# ---------------------------------------------------------------------------


class TestCodeExecutorTool:
    """Tests for CodeExecutorTool schema and basic properties."""

    def test_name(self) -> None:
        tool = CodeExecutorTool()
        assert tool.name == "code_executor"

    def test_custom_timeout(self) -> None:
        tool = CodeExecutorTool(timeout=10.0, max_output_bytes=1000)
        assert tool.timeout == 10.0
        assert tool.max_output_bytes == 1000

    def test_parameters_schema(self) -> None:
        tool = CodeExecutorTool()
        params = tool.parameters
        assert params["type"] == "object"
        assert "code" in params["properties"]
        assert "code" in params["required"]

    def test_to_openai_schema(self) -> None:
        tool = CodeExecutorTool()
        schema = tool.to_openai_schema()
        assert schema["type"] == "function"
        assert schema["function"]["name"] == "code_executor"

    async def test_execute_simple_code(self) -> None:
        """Execute a trivial print statement and verify stdout."""
        tool = CodeExecutorTool(timeout=10.0)
        result = await tool.execute(code="print('hello')")
        assert result.success is True
        assert "hello" in result.output["stdout"]

    async def test_execute_failing_code(self) -> None:
        """Execute code that raises and verify failure result."""
        tool = CodeExecutorTool(timeout=10.0)
        result = await tool.execute(code="raise ValueError('boom')")
        assert result.success is False
        assert result.error is not None
        assert "boom" in result.error


# ---------------------------------------------------------------------------
# FileManagerTool
# ---------------------------------------------------------------------------


class TestFileManagerTool:
    """Tests for FileManagerTool schema, path validation, and basic I/O."""

    def test_name(self) -> None:
        tool = FileManagerTool()
        assert tool.name == "file_manager"

    def test_parameters_schema(self) -> None:
        tool = FileManagerTool()
        params = tool.parameters
        assert params["type"] == "object"
        assert "action" in params["properties"]
        assert "action" in params["required"]

    def test_path_validation_rejects_traversal(self) -> None:
        """Paths that escape the workspace root must be rejected."""
        tool = FileManagerTool(workspace_root="/tmp/workspace_test_xyz")
        resolved = tool._resolve_path("../../etc/passwd")
        assert resolved is None

    def test_path_validation_accepts_valid_path(self) -> None:
        tool = FileManagerTool(workspace_root="/tmp")
        resolved = tool._resolve_path("subdir/file.txt")
        assert resolved is not None
        assert str(resolved).startswith("/tmp")

    async def test_read_nonexistent_file(self) -> None:
        tool = FileManagerTool(workspace_root="/tmp")
        result = await tool.execute(action="read", path="nonexistent_xyz_12345.txt")
        assert result.success is False
        assert "not found" in (result.error or "").lower()

    async def test_write_and_read_file(self) -> None:
        """Write a file and then read it back through the tool."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tool = FileManagerTool(workspace_root=tmpdir)
            write_result = await tool.execute(
                action="write", path="hello.txt", content="test content"
            )
            assert write_result.success is True

            read_result = await tool.execute(action="read", path="hello.txt")
            assert read_result.success is True
            assert read_result.output == "test content"

    async def test_unknown_action(self) -> None:
        tool = FileManagerTool()
        result = await tool.execute(action="delete")
        assert result.success is False
        assert "Unknown action" in (result.error or "")

    async def test_path_outside_workspace_on_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tool = FileManagerTool(workspace_root=tmpdir)
            result = await tool.execute(action="read", path="/etc/passwd")
            assert result.success is False


# ---------------------------------------------------------------------------
# to_openai_schema conversion (generic, on any concrete tool)
# ---------------------------------------------------------------------------


class TestOpenAISchemaConversion:
    """Verify to_openai_schema produces a compliant function definition."""

    @pytest.mark.parametrize(
        "tool_cls",
        [WebSearchTool, CodeExecutorTool, FileManagerTool],
        ids=["web_search", "code_executor", "file_manager"],
    )
    def test_schema_structure(self, tool_cls: type) -> None:
        tool = tool_cls() if tool_cls is not FileManagerTool else tool_cls(workspace_root="/tmp")
        schema = tool.to_openai_schema()
        assert set(schema.keys()) == {"type", "function"}
        fn = schema["function"]
        assert "name" in fn
        assert "description" in fn
        assert "parameters" in fn
        assert isinstance(fn["parameters"], dict)
