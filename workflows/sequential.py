"""Sequential workflow — linear pipeline of agents."""

from __future__ import annotations

import logging
from typing import Any

from agents.base import BaseAgent
from workflows.base import BaseWorkflow, WorkflowResult, WorkflowStep

logger = logging.getLogger(__name__)


class SequentialWorkflow(BaseWorkflow):
    """Execute agents in a fixed linear sequence.

    Each agent receives the output of the previous agent as its input.
    The pipeline stops on the first failure unless `continue_on_error` is set.

    Example:
        workflow = SequentialWorkflow(
            agents=[researcher, coder, reviewer],
            name="research-code-review",
        )
        result = await workflow.run("Build a REST API for user management")
    """

    def __init__(
        self,
        agents: list[BaseAgent],
        *,
        name: str = "sequential",
        continue_on_error: bool = False,
    ) -> None:
        super().__init__(agents, name=name)
        self.continue_on_error = continue_on_error
        self._agent_order = [agent.name for agent in agents]

    async def run(self, input_data: Any) -> WorkflowResult:
        """Execute agents sequentially, passing output forward.

        Args:
            input_data: Initial input for the first agent.

        Returns:
            WorkflowResult with all step outputs and the final result.
        """
        self.steps.clear()
        current_input = input_data

        for agent_name in self._agent_order:
            agent = self.get_agent(agent_name)
            step = WorkflowStep(agent_name=agent_name, input_data=current_input, status="running")
            self.steps.append(step)

            logger.info("[%s] Step %d: %s", self.name, len(self.steps), agent_name)

            try:
                result = await agent.run(current_input)
                step.output = result
                step.status = "completed"
                current_input = result.content
            except Exception as e:
                step.status = "failed"
                step.metadata["error"] = str(e)
                logger.error("[%s] Step %s failed: %s", self.name, agent_name, e)

                if not self.continue_on_error:
                    return WorkflowResult(
                        success=False,
                        steps=self.steps,
                        error=f"Step '{agent_name}' failed: {e}",
                    )

        final_output = self.steps[-1].output if self.steps else None
        return WorkflowResult(
            success=all(s.status == "completed" for s in self.steps),
            steps=self.steps,
            final_output=final_output,
        )
