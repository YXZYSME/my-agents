"""Swarm workflow — peer-to-peer agent collaboration."""

from __future__ import annotations

import logging
from typing import Any

from agents.base import BaseAgent
from workflows.base import BaseWorkflow, WorkflowResult, WorkflowStep

logger = logging.getLogger(__name__)


class SwarmWorkflow(BaseWorkflow):
    """Peer-to-peer swarm where agents hand off to each other.

    Each agent decides which agent should handle the task next by
    returning a handoff signal in its output. The swarm terminates
    when an agent signals completion or max rounds are reached.

    Example:
        workflow = SwarmWorkflow(
            agents=[triage, researcher, coder],
            entry_agent="triage",
            name="support-swarm",
        )
        result = await workflow.run("User reports a bug in the API")
    """

    HANDOFF_PREFIX = "HANDOFF:"
    DONE_SIGNAL = "DONE"

    def __init__(
        self,
        agents: list[BaseAgent],
        *,
        entry_agent: str | None = None,
        name: str = "swarm",
        max_rounds: int = 15,
    ) -> None:
        super().__init__(agents, name=name)
        self.entry_agent = entry_agent or agents[0].name
        self.max_rounds = max_rounds

        if self.entry_agent not in self.agents:
            msg = f"Entry agent '{self.entry_agent}' not in agents"
            raise ValueError(msg)

    async def run(self, input_data: Any) -> WorkflowResult:
        """Execute the swarm workflow.

        Starts with the entry agent and follows handoff signals
        between agents until completion or max rounds.

        Args:
            input_data: Initial input for the entry agent.

        Returns:
            WorkflowResult with the full handoff trace.
        """
        self.steps.clear()
        current_agent_name = self.entry_agent
        current_input = input_data

        for round_num in range(self.max_rounds):
            logger.info(
                "[%s] Round %d: agent=%s", self.name, round_num + 1, current_agent_name
            )

            agent = self.get_agent(current_agent_name)
            step = WorkflowStep(
                agent_name=current_agent_name,
                input_data=current_input,
                status="running",
            )
            self.steps.append(step)

            try:
                result = await agent.run(current_input)
                step.output = result
                step.status = "completed"
            except Exception as e:
                step.status = "failed"
                return WorkflowResult(
                    success=False,
                    steps=self.steps,
                    error=f"Agent '{current_agent_name}' failed: {e}",
                )

            # Check for completion signal
            if self.DONE_SIGNAL in result.content.upper():
                return WorkflowResult(
                    success=True,
                    steps=self.steps,
                    final_output=result,
                    metadata={"rounds": round_num + 1},
                )

            # Check for handoff signal
            next_agent = self._extract_handoff(result.content)
            if next_agent is None:
                # No handoff — treat as completion
                return WorkflowResult(
                    success=True,
                    steps=self.steps,
                    final_output=result,
                    metadata={"rounds": round_num + 1},
                )

            current_agent_name = next_agent
            current_input = result.content

        return WorkflowResult(
            success=False,
            steps=self.steps,
            error=f"Max rounds ({self.max_rounds}) reached",
        )

    def _extract_handoff(self, content: str) -> str | None:
        """Extract handoff target from agent output.

        Looks for 'HANDOFF: agent_name' pattern in the output.

        Args:
            content: Agent's output text.

        Returns:
            Target agent name if handoff found, None otherwise.
        """
        for line in content.split("\n"):
            line = line.strip()
            if line.upper().startswith(self.HANDOFF_PREFIX):
                target = line[len(self.HANDOFF_PREFIX) :].strip().lower()
                if target in self.agents:
                    return target
                logger.warning(
                    "[%s] Unknown handoff target: %s", self.name, target
                )
        return None
