"""Integration tests for AutoGen-based workflows.

These tests require ``autogen-agentchat >= 0.4``, ``autogen-ext``, and a valid
``OPENAI_API_KEY`` environment variable.  They are automatically skipped when
the dependencies or the API key are unavailable.
"""

from __future__ import annotations

import os

import pytest

# Skip the entire module when AutoGen is not installed
autogen_agentchat = pytest.importorskip(
    "autogen_agentchat", reason="autogen-agentchat not installed"
)
autogen_ext = pytest.importorskip("autogen_ext", reason="autogen-ext not installed")

_has_openai_key = bool(os.getenv("OPENAI_API_KEY"))


@pytest.mark.integration
class TestAutoGenAgentCreation:
    """Smoke tests for AutoGen agent construction."""

    @pytest.mark.skipif(not _has_openai_key, reason="OPENAI_API_KEY not set")
    def test_assistant_agent_creation(self) -> None:
        """Verify that an AssistantAgent can be instantiated with a model client."""
        from autogen_agentchat.agents import AssistantAgent
        from autogen_ext.models.openai import OpenAIChatCompletionClient

        client = OpenAIChatCompletionClient(model="gpt-4o")
        agent = AssistantAgent(
            name="test_assistant",
            model_client=client,
            system_message="You are a test agent.",
        )

        assert agent is not None
        assert agent.name == "test_assistant"

    def test_autogen_importable(self) -> None:
        """Basic sanity check that autogen_agentchat is importable."""
        from autogen_agentchat.agents import AssistantAgent  # noqa: F401

        assert callable(AssistantAgent)

    @pytest.mark.skipif(not _has_openai_key, reason="OPENAI_API_KEY not set")
    def test_round_robin_team_creation(self) -> None:
        """Verify that a RoundRobinGroupChat team can be constructed."""
        from autogen_agentchat.agents import AssistantAgent
        from autogen_agentchat.conditions import MaxMessageTermination
        from autogen_agentchat.teams import RoundRobinGroupChat
        from autogen_ext.models.openai import OpenAIChatCompletionClient

        client = OpenAIChatCompletionClient(model="gpt-4o")
        agent_a = AssistantAgent(
            name="agent_a",
            model_client=client,
            system_message="Agent A.",
        )
        agent_b = AssistantAgent(
            name="agent_b",
            model_client=client,
            system_message="Agent B.",
        )
        termination = MaxMessageTermination(max_messages=4)
        team = RoundRobinGroupChat(
            participants=[agent_a, agent_b],
            termination_condition=termination,
        )

        assert team is not None
