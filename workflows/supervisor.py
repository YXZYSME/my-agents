"""Supervisor workflow — central coordinator delegates to workers."""

from __future__ import annotations

import logging
from typing import Any

from agents.base import BaseAgent
from workflows.base import BaseWorkflow, WorkflowResult, WorkflowStep

logger = logging.getLogger(__name__)


class SupervisorWorkflow(BaseWorkflow):
    """Central supervisor agent delegates tasks to worker agents.

    The supervisor decides which agent to invoke next based on the
    current state. Continues until the supervisor signals completion
    or the maximum number of rounds is reached.

    Example:
        workflow = SupervisorWorkflow(
            supervisor=manager_agent,
            workers=[researcher, coder, reviewer],
            name="dev-team",
        )
        result = await workflow.run("Build and test a new feature")
    """

    def __init__(
        self,
        supervisor: BaseAgent,
        workers: list[BaseAgent],
        *,
        name: str = "supervisor",
        max_rounds: int = 10,
    ) -> None:
        all_agents = [supervisor, *workers]
        super().__init__(all_agents, name=name)
        self.supervisor_name = supervisor.name
        self.worker_names = [w.name for w in workers]
        self.max_rounds = max_rounds

    async def run(self, input_data: Any) -> WorkflowResult:
        """Execute the supervisor-worker loop.

        The supervisor is called first to decide which worker to delegate to.
        Worker output is fed back to the supervisor for the next decision.
        Loop continues until the supervisor returns "DONE" or max rounds hit.

        Args:
            input_data: Initial task description.

        Returns:
            WorkflowResult with the full execution trace.
        """
        self.steps.clear()
        context = str(input_data)

        for round_num in range(self.max_rounds):
            logger.info("[%s] Round %d/%d", self.name, round_num + 1, self.max_rounds)

            # Ask supervisor for next action
            supervisor = self.get_agent(self.supervisor_name)
            supervisor_prompt = self._build_supervisor_prompt(context)

            sup_step = WorkflowStep(
                agent_name=self.supervisor_name,
                input_data=supervisor_prompt,
                status="running",
            )
            self.steps.append(sup_step)

            try:
                sup_result = await supervisor.run(supervisor_prompt)
                sup_step.output = sup_result
                sup_step.status = "completed"
            except Exception as e:
                sup_step.status = "failed"
                return WorkflowResult(
                    success=False, steps=self.steps, error=f"Supervisor failed: {e}"
                )

            # Check if supervisor signals completion
            if "DONE" in sup_result.content.upper():
                return WorkflowResult(
                    success=True,
                    steps=self.steps,
                    final_output=sup_result,
                    metadata={"rounds": round_num + 1},
                )

            # Extract worker assignment from supervisor response
            assigned_worker = self._extract_worker_assignment(sup_result.content)
            if assigned_worker is None:
                context = sup_result.content
                continue

            # Execute worker
            worker = self.get_agent(assigned_worker)
            worker_step = WorkflowStep(
                agent_name=assigned_worker,
                input_data=sup_result.content,
                status="running",
            )
            self.steps.append(worker_step)

            try:
                worker_result = await worker.run(sup_result.content)
                worker_step.output = worker_result
                worker_step.status = "completed"
                context = worker_result.content
            except Exception as e:
                worker_step.status = "failed"
                context = f"Worker '{assigned_worker}' failed: {e}"
                logger.error("[%s] Worker %s failed: %s", self.name, assigned_worker, e)

        return WorkflowResult(
            success=False,
            steps=self.steps,
            error=f"Max rounds ({self.max_rounds}) reached",
        )

    def _build_supervisor_prompt(self, context: str) -> str:
        """Build the prompt for the supervisor.

        Args:
            context: Current conversation/task context.

        Returns:
            Formatted supervisor prompt.
        """
        worker_list = ", ".join(self.worker_names)
        return (
            f"Available workers: {worker_list}\n"
            f"Current context:\n{context}\n\n"
            f"Decide which worker to delegate to next, or say DONE if the task is complete."
        )

    def _extract_worker_assignment(self, supervisor_response: str) -> str | None:
        """Extract which worker the supervisor wants to delegate to.

        Args:
            supervisor_response: The supervisor's response text.

        Returns:
            Worker name if found, None otherwise.
        """
        response_lower = supervisor_response.lower()
        for worker_name in self.worker_names:
            if worker_name.lower() in response_lower:
                return worker_name
        return None
