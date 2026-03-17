"""Parallel workflow — fan-out/fan-in pattern."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from agents.base import AgentMessage, BaseAgent
from workflows.base import BaseWorkflow, WorkflowResult, WorkflowStep

logger = logging.getLogger(__name__)


class ParallelWorkflow(BaseWorkflow):
    """Execute agents concurrently and aggregate results.

    All agents receive the same input and run in parallel.
    A configurable aggregator function combines the results.

    Example:
        workflow = ParallelWorkflow(
            agents=[researcher_a, researcher_b, researcher_c],
            aggregator=combine_research,
            name="parallel-research",
        )
        result = await workflow.run("Compare AI agent frameworks")
    """

    def __init__(
        self,
        agents: list[BaseAgent],
        *,
        name: str = "parallel",
        aggregator: Any | None = None,
        max_concurrency: int | None = None,
    ) -> None:
        super().__init__(agents, name=name)
        self.aggregator = aggregator or self._default_aggregator
        self.max_concurrency = max_concurrency

    async def run(self, input_data: Any) -> WorkflowResult:
        """Execute all agents in parallel and aggregate results.

        Args:
            input_data: Input sent to all agents simultaneously.

        Returns:
            WorkflowResult with all outputs and aggregated final result.
        """
        self.steps.clear()

        # Create semaphore for concurrency limiting
        semaphore = asyncio.Semaphore(self.max_concurrency or len(self.agents))

        async def _run_agent(agent_name: str) -> WorkflowStep:
            agent = self.get_agent(agent_name)
            step = WorkflowStep(agent_name=agent_name, input_data=input_data, status="running")

            async with semaphore:
                try:
                    result = await agent.run(input_data)
                    step.output = result
                    step.status = "completed"
                except Exception as e:
                    step.status = "failed"
                    step.metadata["error"] = str(e)
                    logger.error("[%s] Agent %s failed: %s", self.name, agent_name, e)

            return step

        logger.info("[%s] Running %d agents in parallel", self.name, len(self.agents))

        tasks = [_run_agent(name) for name in self.agents]
        self.steps = await asyncio.gather(*tasks)

        # Aggregate results
        completed_outputs = [s.output for s in self.steps if s.output is not None]
        final_output = self.aggregator(completed_outputs)

        return WorkflowResult(
            success=any(s.status == "completed" for s in self.steps),
            steps=list(self.steps),
            final_output=final_output,
        )

    @staticmethod
    def _default_aggregator(outputs: list[AgentMessage]) -> str:
        """Default aggregator: concatenate all outputs.

        Args:
            outputs: List of agent messages to combine.

        Returns:
            Combined string of all outputs.
        """
        return "\n\n---\n\n".join(msg.content for msg in outputs)
