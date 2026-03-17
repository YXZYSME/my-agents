"""Web search implementation using Tavily or Serper APIs."""

from __future__ import annotations

import os
from dataclasses import dataclass

import httpx


@dataclass
class SearchResult:
    """A single web search result."""

    title: str
    url: str
    snippet: str
    score: float = 0.0


async def web_search(
    query: str,
    *,
    max_results: int = 5,
    provider: str | None = None,
) -> list[SearchResult]:
    """Search the web using Tavily or Serper API.

    Args:
        query: The search query string.
        max_results: Maximum number of results to return.
        provider: Force a specific provider ("tavily" or "serper").
            Auto-detects from available API keys if not specified.

    Returns:
        List of SearchResult objects.
    """
    if provider is None:
        provider = _detect_provider()

    if provider == "tavily":
        return await _search_tavily(query, max_results)
    elif provider == "serper":
        return await _search_serper(query, max_results)
    else:
        msg = f"Unknown search provider: {provider}. Use 'tavily' or 'serper'."
        raise ValueError(msg)


def _detect_provider() -> str:
    """Detect which search provider is configured."""
    if os.getenv("TAVILY_API_KEY"):
        return "tavily"
    if os.getenv("SERPER_API_KEY"):
        return "serper"
    msg = "No search API key found. Set TAVILY_API_KEY or SERPER_API_KEY in .env"
    raise EnvironmentError(msg)


async def _search_tavily(query: str, max_results: int) -> list[SearchResult]:
    """Execute search using Tavily API."""
    api_key = os.environ["TAVILY_API_KEY"]
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "max_results": max_results,
                "include_answer": False,
            },
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()

    return [
        SearchResult(
            title=r.get("title", ""),
            url=r.get("url", ""),
            snippet=r.get("content", ""),
            score=r.get("score", 0.0),
        )
        for r in data.get("results", [])
    ]


async def _search_serper(query: str, max_results: int) -> list[SearchResult]:
    """Execute search using Serper API."""
    api_key = os.environ["SERPER_API_KEY"]
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://google.serper.dev/search",
            json={"q": query, "num": max_results},
            headers={"X-API-KEY": api_key},
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()

    return [
        SearchResult(
            title=r.get("title", ""),
            url=r.get("link", ""),
            snippet=r.get("snippet", ""),
        )
        for r in data.get("organic", [])
    ]
