"""Reviewer agent implementation."""

from __future__ import annotations

import logging
from typing import Any

from agents.base import AgentConfig, AgentMessage, BaseAgent
from agents.reviewer.prompts import REVIEWER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class ReviewerAgent(BaseAgent):
    """Agent specialized in code review, quality assurance, and testing.

    The reviewer agent excels at:
    - Reviewing code changes for correctness and style
    - Identifying potential bugs and security issues
    - Suggesting improvements and refactoring opportunities
    - Verifying test coverage and quality
    """

    def __init__(
        self,
        config: AgentConfig | None = None,
        *,
        strict_mode: bool = False,
    ) -> None:
        if config is None:
            config = AgentConfig(
                name="reviewer",
                description="Code review and quality assurance agent",
                system_prompt=REVIEWER_SYSTEM_PROMPT,
                tools=["code_executor", "file_manager"],
                temperature=0.0,
            )
        super().__init__(config)
        self.strict_mode = strict_mode

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        """Execute a code review task.

        Args:
            input_data: Code diff string or structured request with
                'diff', 'files', and optional 'focus_areas' keys.

        Returns:
            AgentMessage with review findings.
        """
        if isinstance(input_data, str):
            diff = input_data
            focus_areas: list[str] = []
        else:
            diff = input_data.get("diff", "")
            focus_areas = input_data.get("focus_areas", [])

        logger.info("Reviewing code (strict=%s, focus=%s)", self.strict_mode, focus_areas)

        self.add_message("user", diff)

        result = AgentMessage(
            role="assistant",
            content=f"Code review completed (strict={self.strict_mode})",
            name=self.name,
            metadata={"strict_mode": self.strict_mode, "focus_areas": focus_areas},
        )

        self.add_message("assistant", result.content)
        return result
