"""Coder agent implementation."""

from __future__ import annotations

import logging
from typing import Any

from agents.base import AgentConfig, AgentMessage, BaseAgent
from agents.coder.prompts import CODER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class CoderAgent(BaseAgent):
    """Agent specialized in code generation, modification, and refactoring.

    The coder agent excels at:
    - Writing new code based on specifications
    - Modifying existing code with targeted changes
    - Refactoring for improved quality and performance
    - Generating tests for existing code
    """

    def __init__(
        self,
        config: AgentConfig | None = None,
        *,
        language: str = "python",
    ) -> None:
        if config is None:
            config = AgentConfig(
                name="coder",
                description="Code generation and refactoring agent",
                system_prompt=CODER_SYSTEM_PROMPT,
                tools=["code_executor", "file_manager"],
            )
        super().__init__(config)
        self.language = language

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        """Execute a coding task.

        Args:
            input_data: Coding task description or structured request with
                'task', 'files', and optional 'constraints' keys.

        Returns:
            AgentMessage with generated or modified code.
        """
        if isinstance(input_data, str):
            task = input_data
            files: list[str] = []
        else:
            task = input_data.get("task", "")
            files = input_data.get("files", [])

        logger.info("Coding task: %s (files: %s)", task, files)

        self.add_message("user", task)

        result = AgentMessage(
            role="assistant",
            content=f"Coding task received: {task}",
            name=self.name,
            metadata={"task": task, "files": files, "language": self.language},
        )

        self.add_message("assistant", result.content)
        return result
