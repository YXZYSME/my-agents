"""Unit tests for the agents module (base, researcher, coder, reviewer)."""

from __future__ import annotations

from typing import Any

import pytest

from agents.base import AgentConfig, AgentMessage, BaseAgent
from agents.coder.agent import CoderAgent
from agents.researcher.agent import ResearcherAgent
from agents.reviewer.agent import ReviewerAgent


# ---------------------------------------------------------------------------
# BaseAgent — abstract contract
# ---------------------------------------------------------------------------


class TestBaseAgentAbstract:
    """BaseAgent must not be directly instantiable."""

    def test_cannot_instantiate_base_agent(self) -> None:
        """BaseAgent is abstract and should raise TypeError on direct instantiation."""
        config = AgentConfig(name="abstract-test")
        with pytest.raises(TypeError):
            BaseAgent(config)  # type: ignore[abstract]


# ---------------------------------------------------------------------------
# AgentConfig
# ---------------------------------------------------------------------------


class TestAgentConfig:
    """Tests for the AgentConfig pydantic model."""

    def test_creation_with_defaults(self) -> None:
        cfg = AgentConfig(name="minimal")
        assert cfg.name == "minimal"
        assert cfg.description == ""
        assert cfg.model == "gpt-4o"
        assert cfg.temperature == 0.0
        assert cfg.max_tokens == 4096
        assert cfg.system_prompt == ""
        assert cfg.tools == []
        assert cfg.metadata == {}

    def test_creation_with_all_fields(self) -> None:
        cfg = AgentConfig(
            name="full",
            description="Full config",
            model="claude-sonnet-4-20250514",
            temperature=0.7,
            max_tokens=2048,
            system_prompt="Be helpful.",
            tools=["web_search", "code_executor"],
            metadata={"env": "test"},
        )
        assert cfg.name == "full"
        assert cfg.model == "claude-sonnet-4-20250514"
        assert cfg.temperature == 0.7
        assert cfg.tools == ["web_search", "code_executor"]
        assert cfg.metadata == {"env": "test"}

    def test_missing_required_field_raises(self) -> None:
        with pytest.raises(Exception):  # Pydantic ValidationError
            AgentConfig()  # type: ignore[call-arg]  # name is required


# ---------------------------------------------------------------------------
# AgentMessage
# ---------------------------------------------------------------------------


class TestAgentMessage:
    """Tests for the AgentMessage pydantic model."""

    def test_minimal_creation(self) -> None:
        msg = AgentMessage(role="user", content="hello")
        assert msg.role == "user"
        assert msg.content == "hello"
        assert msg.name is None
        assert msg.tool_call_id is None
        assert msg.metadata == {}

    def test_full_creation(self) -> None:
        msg = AgentMessage(
            role="tool",
            content="result",
            name="web_search",
            tool_call_id="call_abc",
            metadata={"latency_ms": 120},
        )
        assert msg.role == "tool"
        assert msg.name == "web_search"
        assert msg.tool_call_id == "call_abc"
        assert msg.metadata["latency_ms"] == 120


# ---------------------------------------------------------------------------
# ResearcherAgent
# ---------------------------------------------------------------------------


class TestResearcherAgent:
    """Tests for ResearcherAgent instantiation and basic run."""

    def test_default_instantiation(self) -> None:
        agent = ResearcherAgent()
        assert agent.name == "researcher"
        assert agent.search_depth == 5
        assert "web_search" in agent.config.tools

    def test_custom_config(self) -> None:
        cfg = AgentConfig(name="custom-researcher", description="Custom")
        agent = ResearcherAgent(config=cfg, search_depth=10)
        assert agent.name == "custom-researcher"
        assert agent.search_depth == 10

    async def test_run_string_input(self) -> None:
        agent = ResearcherAgent()
        result = await agent.run("What is LangGraph?")
        assert result.role == "assistant"
        assert "Research Query: What is LangGraph?" in result.content
        assert result.name == "researcher"
        assert result.metadata["query"] == "What is LangGraph?"

    async def test_run_dict_input(self) -> None:
        agent = ResearcherAgent()
        result = await agent.run({"query": "AI agents", "context": "year 2025"})
        assert "Research Query: AI agents" in result.content
        assert "Context: year 2025" in result.content


# ---------------------------------------------------------------------------
# CoderAgent
# ---------------------------------------------------------------------------


class TestCoderAgent:
    """Tests for CoderAgent instantiation and basic run."""

    def test_default_instantiation(self) -> None:
        agent = CoderAgent()
        assert agent.name == "coder"
        assert agent.language == "python"
        assert "code_executor" in agent.config.tools

    def test_custom_language(self) -> None:
        agent = CoderAgent(language="typescript")
        assert agent.language == "typescript"

    async def test_run_string_input(self) -> None:
        agent = CoderAgent()
        result = await agent.run("Write a hello world script")
        assert result.role == "assistant"
        assert "Coding task received" in result.content
        assert result.metadata["language"] == "python"

    async def test_run_dict_input(self) -> None:
        agent = CoderAgent()
        result = await agent.run({"task": "refactor", "files": ["main.py"]})
        assert result.metadata["task"] == "refactor"
        assert result.metadata["files"] == ["main.py"]


# ---------------------------------------------------------------------------
# ReviewerAgent
# ---------------------------------------------------------------------------


class TestReviewerAgent:
    """Tests for ReviewerAgent instantiation and basic run."""

    def test_default_instantiation(self) -> None:
        agent = ReviewerAgent()
        assert agent.name == "reviewer"
        assert agent.strict_mode is False

    def test_strict_mode(self) -> None:
        agent = ReviewerAgent(strict_mode=True)
        assert agent.strict_mode is True

    async def test_run_string_input(self) -> None:
        agent = ReviewerAgent()
        result = await agent.run("diff --git a/foo.py b/foo.py")
        assert "Code review completed" in result.content
        assert result.metadata["strict_mode"] is False

    async def test_run_dict_input(self) -> None:
        agent = ReviewerAgent(strict_mode=True)
        result = await agent.run({"diff": "patch data", "focus_areas": ["security"]})
        assert result.metadata["strict_mode"] is True
        assert result.metadata["focus_areas"] == ["security"]


# ---------------------------------------------------------------------------
# Conversation history & context manager
# ---------------------------------------------------------------------------


class TestAgentConversationHistory:
    """Tests for add_message / clear_history on a concrete agent."""

    def test_add_message(self, sample_agent: BaseAgent) -> None:
        sample_agent.add_message("user", "hi")
        assert len(sample_agent.conversation_history) == 1
        assert sample_agent.conversation_history[0].role == "user"
        assert sample_agent.conversation_history[0].content == "hi"

    def test_clear_history(self, sample_agent: BaseAgent) -> None:
        sample_agent.add_message("user", "one")
        sample_agent.add_message("assistant", "two")
        assert len(sample_agent.conversation_history) == 2
        sample_agent.clear_history()
        assert len(sample_agent.conversation_history) == 0

    async def test_run_appends_to_history(self, sample_agent: BaseAgent) -> None:
        await sample_agent.run("ping")
        # SimpleAgent adds both a user and assistant message per run
        assert len(sample_agent.conversation_history) == 2
        assert sample_agent.conversation_history[0].role == "user"
        assert sample_agent.conversation_history[1].role == "assistant"


class TestAgentContextManager:
    """Test async context manager (setup / teardown)."""

    async def test_context_manager_sets_initialized(self, sample_agent: Any) -> None:
        assert sample_agent._is_initialized is False
        async with sample_agent as agent:
            assert agent._is_initialized is True
        assert sample_agent._is_initialized is False

    async def test_repr(self, sample_agent: Any) -> None:
        assert "SimpleAgent" in repr(sample_agent)
        assert "test-agent" in repr(sample_agent)
