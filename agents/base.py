"""Base agent abstract class."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class AgentConfig(BaseModel):
    """Configuration for an agent."""

    name: str
    description: str = ""
    model: str = "gpt-4o"
    temperature: float = 0.0
    max_tokens: int = 4096
    system_prompt: str = ""
    tools: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentMessage(BaseModel):
    """A message in an agent conversation."""

    role: str  # "system", "user", "assistant", "tool"
    content: str
    name: str | None = None
    tool_call_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class BaseAgent(ABC):
    """Abstract base class for all agents.

    Subclasses must implement the `run` method to define agent behavior.
    Optionally override `setup` for initialization and `teardown` for cleanup.
    """

    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self.conversation_history: list[AgentMessage] = []
        self._is_initialized = False

    @property
    def name(self) -> str:
        """Agent name from config."""
        return self.config.name

    async def setup(self) -> None:
        """Initialize agent resources. Override for custom setup."""
        self._is_initialized = True

    async def teardown(self) -> None:
        """Clean up agent resources. Override for custom cleanup."""
        self._is_initialized = False

    @abstractmethod
    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        """Execute the agent's main logic.

        Args:
            input_data: Input string or structured data for the agent.

        Returns:
            AgentMessage with the agent's response.
        """
        ...

    async def __aenter__(self) -> BaseAgent:
        """Async context manager entry."""
        await self.setup()
        return self

    async def __aexit__(self, *exc: object) -> None:
        """Async context manager exit."""
        await self.teardown()

    def add_message(self, role: str, content: str) -> None:
        """Add a message to conversation history.

        Args:
            role: Message role (system, user, assistant, tool).
            content: Message content.
        """
        self.conversation_history.append(AgentMessage(role=role, content=content))

    def clear_history(self) -> None:
        """Clear conversation history."""
        self.conversation_history.clear()

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name={self.name!r})"
