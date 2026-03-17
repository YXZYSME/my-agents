"""End-to-end tests exercising full multi-agent pipelines.

These tests use mock agents (no LLM calls) to validate the complete
workflow orchestration, from initial input through all pipeline stages
to the final aggregated result.
"""

from __future__ import annotations

from typing import Any

import pytest

from agents.base import AgentConfig, AgentMessage, BaseAgent
from agents.coder.agent import CoderAgent
from agents.researcher.agent import ResearcherAgent
from agents.reviewer.agent import ReviewerAgent
from workflows.parallel import ParallelWorkflow
from workflows.sequential import SequentialWorkflow
from workflows.supervisor import SupervisorWorkflow
from workflows.swarm import SwarmWorkflow


# ---------------------------------------------------------------------------
# Helper agents
# ---------------------------------------------------------------------------


class MockSupervisor(BaseAgent):
    """Supervisor that delegates to 'researcher' on the first call, then DONE."""

    def __init__(self, config: AgentConfig) -> None:
        super().__init__(config)
        self._calls = 0

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        self._calls += 1
        if self._calls == 1:
            return AgentMessage(
                role="assistant",
                content="Delegate to researcher: gather info",
                name=self.name,
            )
        return AgentMessage(
            role="assistant",
            content="DONE — pipeline complete",
            name=self.name,
        )


# ---------------------------------------------------------------------------
# E2E tests
# ---------------------------------------------------------------------------


@pytest.mark.e2e
class TestFullSequentialPipeline:
    """Run a Researcher -> Coder -> Reviewer sequential pipeline end-to-end."""

    async def test_three_stage_pipeline(self) -> None:
        researcher = ResearcherAgent()
        coder = CoderAgent()
        reviewer = ReviewerAgent()

        wf = SequentialWorkflow(
            agents=[researcher, coder, reviewer],
            name="research-code-review",
        )

        result = await wf.run("Build a REST API for user management")

        assert result.success is True
        assert len(result.steps) == 3

        # Each step completed
        for step in result.steps:
            assert step.status == "completed"
            assert step.output is not None

        # First step is researcher
        assert result.steps[0].agent_name == "researcher"
        assert "Research Query" in result.steps[0].output.content

        # Second step is coder — received researcher output as input
        assert result.steps[1].agent_name == "coder"
        assert "Coding task received" in result.steps[1].output.content

        # Third step is reviewer — received coder output as input
        assert result.steps[2].agent_name == "reviewer"
        assert "Code review completed" in result.steps[2].output.content

        # Final output is the reviewer's message
        assert result.final_output is not None
        assert result.final_output.name == "reviewer"

    async def test_pipeline_with_context_manager(self) -> None:
        """Verify setup/teardown via async context manager."""
        researcher = ResearcherAgent()
        coder = CoderAgent()

        wf = SequentialWorkflow(agents=[researcher, coder])

        async with wf:
            assert researcher._is_initialized is True
            assert coder._is_initialized is True
            result = await wf.run("Write tests for the API")
            assert result.success is True

        # After exiting, agents are torn down
        assert researcher._is_initialized is False
        assert coder._is_initialized is False


@pytest.mark.e2e
class TestFullParallelPipeline:
    """Run multiple researchers in parallel and aggregate."""

    async def test_parallel_research(self) -> None:
        r1 = ResearcherAgent(
            config=AgentConfig(name="researcher_a", description="First"),
            search_depth=3,
        )
        r2 = ResearcherAgent(
            config=AgentConfig(name="researcher_b", description="Second"),
            search_depth=5,
        )

        wf = ParallelWorkflow(agents=[r1, r2], name="parallel-research")
        result = await wf.run("Compare LangGraph vs AutoGen")

        assert result.success is True
        assert len(result.steps) == 2
        # Both agents should have completed
        agent_names = {s.agent_name for s in result.steps}
        assert agent_names == {"researcher_a", "researcher_b"}
        # Default aggregator concatenates content from both agents
        assert "Search Depth: 3" in str(result.final_output)
        assert "Search Depth: 5" in str(result.final_output)


@pytest.mark.e2e
class TestFullSupervisorPipeline:
    """Run a supervisor-worker pipeline end-to-end."""

    async def test_supervisor_delegates_to_researcher(self) -> None:
        supervisor = MockSupervisor(
            config=AgentConfig(name="supervisor", description="Manager"),
        )
        researcher = ResearcherAgent()

        wf = SupervisorWorkflow(
            supervisor=supervisor,
            workers=[researcher],
            max_rounds=5,
        )
        result = await wf.run("Research AI frameworks")

        assert result.success is True
        assert "DONE" in result.final_output.content.upper()
        # At least 2 supervisor calls + 1 worker call
        assert len(result.steps) >= 3


@pytest.mark.e2e
class TestFullSwarmPipeline:
    """Run a swarm pipeline with handoffs end-to-end."""

    async def test_swarm_with_real_agents(self) -> None:
        """Researcher hands off to coder, coder produces final answer (no handoff)."""

        class HandoffResearcher(BaseAgent):
            async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
                return AgentMessage(
                    role="assistant",
                    content="Research findings gathered.\nHANDOFF: coder",
                    name=self.name,
                )

        class FinalCoder(BaseAgent):
            async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
                # Important: do NOT echo input_data — it may contain HANDOFF:
                # signals from the previous agent, causing infinite loops.
                return AgentMessage(
                    role="assistant",
                    content="Code generated successfully.",
                    name=self.name,
                )

        researcher = HandoffResearcher(
            config=AgentConfig(name="researcher", description="Researches"),
        )
        coder = FinalCoder(
            config=AgentConfig(name="coder", description="Codes"),
        )

        wf = SwarmWorkflow(
            agents=[researcher, coder],
            entry_agent="researcher",
        )
        result = await wf.run("Build a feature")

        assert result.success is True
        assert len(result.steps) == 2
        assert result.steps[0].agent_name == "researcher"
        assert result.steps[1].agent_name == "coder"
        assert "Code generated" in result.final_output.content
