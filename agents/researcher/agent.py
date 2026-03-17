"""Researcher agent implementation."""

from __future__ import annotations

import logging
from typing import Any

from agents.base import AgentConfig, AgentMessage, BaseAgent
from agents.researcher.prompts import RESEARCHER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class ResearcherAgent(BaseAgent):
    """Agent specialized in information gathering, web search, and analysis.

    The researcher agent excels at:
    - Searching the web for up-to-date information
    - Synthesizing findings from multiple sources
    - Providing structured research summaries
    - Fact-checking and source verification
    """

    def __init__(
        self,
        config: AgentConfig | None = None,
        *,
        search_depth: int = 5,
    ) -> None:
        if config is None:
            config = AgentConfig(
                name="researcher",
                description="Information gathering and analysis agent",
                system_prompt=RESEARCHER_SYSTEM_PROMPT,
                tools=["web_search", "file_manager"],
            )
        super().__init__(config)
        self.search_depth = search_depth

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        """Execute a research task.

        Args:
            input_data: Research query string or structured request with
                'query' and optional 'context' keys.

        Returns:
            AgentMessage with research findings.
        """
        if isinstance(input_data, str):
            query = input_data
            context = ""
        else:
            query = input_data.get("query", "")
            context = input_data.get("context", "")

        logger.info("Researching: %s", query)

        self.add_message("user", query)

        # Build research prompt with context
        research_prompt = self._build_research_prompt(query, context)

        # In a real implementation, this would call an LLM with tools.
        # This template provides the structure for users to plug in their
        # preferred LLM provider.
        result = AgentMessage(
            role="assistant",
            content=research_prompt,
            name=self.name,
            metadata={"query": query, "search_depth": self.search_depth},
        )

        self.add_message("assistant", result.content)
        return result

    def _build_research_prompt(self, query: str, context: str) -> str:
        """Build the research prompt with optional context.

        Args:
            query: The research query.
            context: Additional context for the research.

        Returns:
            Formatted research prompt.
        """
        parts = [f"Research Query: {query}"]
        if context:
            parts.append(f"Context: {context}")
        parts.append(f"Search Depth: {self.search_depth} sources")
        return "\n".join(parts)
