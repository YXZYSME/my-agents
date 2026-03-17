"""Base workflow abstract class."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from agents.base import AgentMessage, BaseAgent

logger = logging.getLogger(__name__)


class WorkflowStep(BaseModel):
    """A single step in a workflow execution."""

    agent_name: str
    input_data: Any
    output: AgentMessage | None = None
    status: str = "pending"  # pending, running, completed, failed
    metadata: dict[str, Any] = Field(default_factory=dict)


class WorkflowResult(BaseModel):
    """Result of a complete workflow execution."""

    success: bool
    steps: list[WorkflowStep] = Field(default_factory=list)
    final_output: Any = None
    error: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class BaseWorkflow(ABC):
    """Abstract base class for workflow orchestration patterns.

    A workflow coordinates multiple agents to accomplish a complex task.
    Subclasses implement specific patterns (sequential, parallel, supervisor, swarm).
    """

    def __init__(self, agents: list[BaseAgent], *, name: str = "workflow") -> None:
        self.agents = {agent.name: agent for agent in agents}
        self.name = name
        self.steps: list[WorkflowStep] = []

    def get_agent(self, name: str) -> BaseAgent:
        """Get an agent by name.

        Args:
            name: Agent name.

        Returns:
            The matching BaseAgent instance.

        Raises:
            KeyError: If no agent with that name exists.
        """
        if name not in self.agents:
            msg = f"Agent '{name}' not found. Available: {list(self.agents.keys())}"
            raise KeyError(msg)
        return self.agents[name]

    @abstractmethod
    async def run(self, input_data: Any) -> WorkflowResult:
        """Execute the workflow.

        Args:
            input_data: Initial input for the workflow.

        Returns:
            WorkflowResult with execution details and final output.
        """
        ...

    async def setup(self) -> None:
        """Initialize all agents in the workflow."""
        for agent in self.agents.values():
            await agent.setup()

    async def teardown(self) -> None:
        """Clean up all agents in the workflow."""
        for agent in self.agents.values():
            await agent.teardown()

    async def __aenter__(self) -> BaseWorkflow:
        await self.setup()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.teardown()
