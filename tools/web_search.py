"""Web search tool using Tavily or Serper APIs."""

from __future__ import annotations

import os
from typing import Any

import httpx

from tools.base import BaseTool, ToolResult


class WebSearchTool(BaseTool):
    """Web search tool for retrieving real-time information.

    Supports Tavily and Serper as search backends. Configure by setting
    the appropriate API key in environment variables.
    """

    @property
    def name(self) -> str:
        return "web_search"

    @property
    def description(self) -> str:
        return (
            "Search the web for real-time information. Returns a list of "
            "relevant results with titles, URLs, and content snippets."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return",
                    "default": 5,
                },
            },
            "required": ["query"],
        }

    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute a web search.

        Args:
            **kwargs: Must include 'query'. Optional 'max_results' (default 5).

        Returns:
            ToolResult with list of search results.
        """
        query = kwargs["query"]
        max_results = kwargs.get("max_results", 5)

        try:
            if os.getenv("TAVILY_API_KEY"):
                results = await self._search_tavily(query, max_results)
            elif os.getenv("SERPER_API_KEY"):
                results = await self._search_serper(query, max_results)
            else:
                return ToolResult(
                    success=False,
                    error="No search API key configured. Set TAVILY_API_KEY or SERPER_API_KEY.",
                )
            return ToolResult(success=True, output=results)
        except httpx.HTTPStatusError as e:
            return ToolResult(success=False, error=f"Search API error: {e.response.status_code}")
        except httpx.RequestError as e:
            return ToolResult(success=False, error=f"Network error: {e}")

    async def _search_tavily(self, query: str, max_results: int) -> list[dict[str, str]]:
        """Search using Tavily API."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": os.environ["TAVILY_API_KEY"],
                    "query": query,
                    "max_results": max_results,
                },
                timeout=30.0,
            )
            resp.raise_for_status()
            data = resp.json()

        return [
            {"title": r["title"], "url": r["url"], "content": r.get("content", "")}
            for r in data.get("results", [])
        ]

    async def _search_serper(self, query: str, max_results: int) -> list[dict[str, str]]:
        """Search using Serper API."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://google.serper.dev/search",
                json={"q": query, "num": max_results},
                headers={"X-API-KEY": os.environ["SERPER_API_KEY"]},
                timeout=30.0,
            )
            resp.raise_for_status()
            data = resp.json()

        return [
            {"title": r["title"], "url": r["link"], "content": r.get("snippet", "")}
            for r in data.get("organic", [])
        ]
