"""Shared test fixtures for the agentic-monorepo-template test suite."""

from __future__ import annotations

from typing import Any

import pytest

from agents.base import AgentConfig, AgentMessage, BaseAgent
from guardrails.budget_limiter import BudgetLimiter
from memory.short_term import ShortTermMemory
from observability.metrics import MetricsCollector


# ---------------------------------------------------------------------------
# A concrete agent for testing (BaseAgent is abstract, so we need a subclass)
# ---------------------------------------------------------------------------


class SimpleAgent(BaseAgent):
    """Minimal concrete agent used in tests."""

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        text = input_data if isinstance(input_data, str) else str(input_data)
        self.add_message("user", text)
        response = AgentMessage(
            role="assistant",
            content=f"Echo: {text}",
            name=self.name,
        )
        self.add_message("assistant", response.content)
        return response


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def agent_config() -> AgentConfig:
    """Return a basic AgentConfig for testing."""
    return AgentConfig(
        name="test-agent",
        description="A test agent",
        model="gpt-4o",
        temperature=0.0,
        max_tokens=1024,
        system_prompt="You are a test agent.",
        tools=["web_search"],
    )


@pytest.fixture()
def sample_agent(agent_config: AgentConfig) -> SimpleAgent:
    """Return a SimpleAgent instance wired with *agent_config*."""
    return SimpleAgent(config=agent_config)


@pytest.fixture()
def short_term_memory() -> ShortTermMemory:
    """Return a ShortTermMemory with a small capacity for fast eviction tests."""
    return ShortTermMemory(max_entries=5)


@pytest.fixture()
def metrics_collector() -> MetricsCollector:
    """Return a fresh MetricsCollector."""
    return MetricsCollector()


@pytest.fixture()
def budget_limiter() -> BudgetLimiter:
    """Return a BudgetLimiter with tight limits for testing."""
    return BudgetLimiter(max_tokens=1000, max_cost_usd=0.10)
