"""Integration tests for LangGraph-based workflows.

These tests require ``langchain-openai``, ``langgraph``, and a valid
``OPENAI_API_KEY`` environment variable.  They are automatically skipped
when the dependencies or the API key are unavailable.
"""

from __future__ import annotations

import os

import pytest

# Skip the entire module when LangGraph is not installed
langgraph = pytest.importorskip("langgraph", reason="langgraph not installed")
langchain_openai = pytest.importorskip("langchain_openai", reason="langchain-openai not installed")

_has_openai_key = bool(os.getenv("OPENAI_API_KEY"))


@pytest.mark.integration
class TestLangGraphReActAgent:
    """Smoke tests for the LangGraph ReAct agent example."""

    @pytest.mark.skipif(not _has_openai_key, reason="OPENAI_API_KEY not set")
    def test_create_react_agent_builds_successfully(self) -> None:
        """Verify that create_react_agent returns a runnable graph object."""
        from langchain_core.tools import tool
        from langchain_openai import ChatOpenAI
        from langgraph.prebuilt import create_react_agent

        @tool
        def dummy_tool(query: str) -> str:
            """A no-op tool for testing."""
            return f"result for {query}"

        llm = ChatOpenAI(model="gpt-4o", temperature=0)
        agent = create_react_agent(model=llm, tools=[dummy_tool])

        # The agent should be a compiled graph with an invoke method
        assert agent is not None
        assert callable(getattr(agent, "invoke", None))
        assert callable(getattr(agent, "ainvoke", None))

    def test_langgraph_importable(self) -> None:
        """Basic sanity check that the langgraph package is importable."""
        from langgraph.prebuilt import create_react_agent  # noqa: F401

        assert callable(create_react_agent)
