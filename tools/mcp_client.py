"""Model Context Protocol (MCP) client for tool discovery and invocation."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from tools.base import BaseTool, ToolResult

logger = logging.getLogger(__name__)


class MCPClient:
    """Client for interacting with MCP-compatible tool servers.

    The Model Context Protocol (MCP) enables standardized communication
    between AI agents and external tool providers. This client handles
    tool discovery, schema retrieval, and invocation.
    """

    def __init__(self, server_url: str, *, timeout: float = 30.0) -> None:
        self.server_url = server_url.rstrip("/")
        self.timeout = timeout
        self._tools: dict[str, dict[str, Any]] = {}

    async def discover_tools(self) -> list[dict[str, Any]]:
        """Discover available tools from the MCP server.

        Returns:
            List of tool definitions with name, description, and parameters.
        """
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.server_url}/tools",
                timeout=self.timeout,
            )
            response.raise_for_status()
            tools = response.json().get("tools", [])

        self._tools = {tool["name"]: tool for tool in tools}
        logger.info("Discovered %d tools from %s", len(tools), self.server_url)
        return tools

    async def invoke_tool(self, tool_name: str, arguments: dict[str, Any]) -> ToolResult:
        """Invoke a tool on the MCP server.

        Args:
            tool_name: Name of the tool to invoke.
            arguments: Tool arguments matching its parameter schema.

        Returns:
            ToolResult with the tool's output.
        """
        if tool_name not in self._tools:
            return ToolResult(
                success=False,
                error=f"Unknown tool: {tool_name}. Run discover_tools() first.",
            )

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.server_url}/tools/{tool_name}/invoke",
                    json={"arguments": arguments},
                    timeout=self.timeout,
                )
                response.raise_for_status()
                data = response.json()

            return ToolResult(
                success=True,
                output=data.get("result"),
                metadata={"tool": tool_name},
            )
        except httpx.HTTPStatusError as e:
            return ToolResult(
                success=False,
                error=f"MCP tool error ({e.response.status_code}): {e.response.text}",
            )
        except httpx.RequestError as e:
            return ToolResult(success=False, error=f"MCP connection error: {e}")

    def get_tool_schemas(self) -> list[dict[str, Any]]:
        """Get OpenAI-compatible function schemas for all discovered tools.

        Returns:
            List of tool schemas in OpenAI function calling format.
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool.get("description", ""),
                    "parameters": tool.get("inputSchema", {}),
                },
            }
            for tool in self._tools.values()
        ]


class MCPToolAdapter(BaseTool):
    """Adapter that wraps an MCP tool as a BaseTool.

    Allows MCP-discovered tools to be used interchangeably with
    locally-defined tools.
    """

    def __init__(self, client: MCPClient, tool_def: dict[str, Any]) -> None:
        self._client = client
        self._tool_def = tool_def

    @property
    def name(self) -> str:
        return self._tool_def["name"]

    @property
    def description(self) -> str:
        return self._tool_def.get("description", "")

    @property
    def parameters(self) -> dict[str, Any]:
        return self._tool_def.get("inputSchema", {})

    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute the MCP tool via the client.

        Args:
            **kwargs: Tool parameters.

        Returns:
            ToolResult from the MCP server.
        """
        return await self._client.invoke_tool(self.name, kwargs)
