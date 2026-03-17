"""Unit tests for the workflows module (base, sequential, parallel, supervisor, swarm)."""

from __future__ import annotations

from typing import Any

import pytest

from agents.base import AgentConfig, AgentMessage, BaseAgent
from workflows.base import BaseWorkflow, WorkflowResult, WorkflowStep
from workflows.parallel import ParallelWorkflow
from workflows.sequential import SequentialWorkflow
from workflows.supervisor import SupervisorWorkflow
from workflows.swarm import SwarmWorkflow


# ---------------------------------------------------------------------------
# Helpers — lightweight mock agents
# ---------------------------------------------------------------------------


class EchoAgent(BaseAgent):
    """Agent that echoes back the input prefixed with its name."""

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        text = input_data if isinstance(input_data, str) else str(input_data)
        return AgentMessage(
            role="assistant",
            content=f"[{self.name}] {text}",
            name=self.name,
        )


class FailingAgent(BaseAgent):
    """Agent that always raises an exception."""

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        msg = f"{self.name} failed intentionally"
        raise RuntimeError(msg)


class SupervisorAgent(BaseAgent):
    """Fake supervisor that delegates to a specific worker then signals DONE."""

    def __init__(self, config: AgentConfig, *, delegate_to: str) -> None:
        super().__init__(config)
        self._delegate_to = delegate_to
        self._call_count = 0

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        self._call_count += 1
        if self._call_count == 1:
            # First call: delegate to a worker (avoid echoing the prompt)
            return AgentMessage(
                role="assistant",
                content=f"Please ask {self._delegate_to} to handle this task",
                name=self.name,
            )
        # Second call: signal completion
        return AgentMessage(
            role="assistant",
            content="DONE — all tasks completed",
            name=self.name,
        )


class HandoffAgent(BaseAgent):
    """Agent that hands off to a specified next agent via the HANDOFF: protocol."""

    def __init__(self, config: AgentConfig, *, handoff_to: str | None = None) -> None:
        super().__init__(config)
        self._handoff_to = handoff_to

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        if self._handoff_to:
            content = f"Processed by {self.name}.\nHANDOFF: {self._handoff_to}"
        else:
            # Do NOT echo back input_data — it may contain HANDOFF: signals
            # from a previous agent, which would cause an infinite loop.
            content = f"Final answer from {self.name}."
        return AgentMessage(role="assistant", content=content, name=self.name)


def _make_config(name: str) -> AgentConfig:
    return AgentConfig(name=name, description=f"{name} agent")


# ---------------------------------------------------------------------------
# BaseWorkflow — abstract contract
# ---------------------------------------------------------------------------


class TestBaseWorkflowAbstract:
    def test_cannot_instantiate_base_workflow(self) -> None:
        agent = EchoAgent(config=_make_config("a"))
        with pytest.raises(TypeError):
            BaseWorkflow([agent])  # type: ignore[abstract]


# ---------------------------------------------------------------------------
# SequentialWorkflow
# ---------------------------------------------------------------------------


class TestSequentialWorkflow:
    async def test_runs_agents_in_order(self) -> None:
        agents = [
            EchoAgent(config=_make_config("first")),
            EchoAgent(config=_make_config("second")),
            EchoAgent(config=_make_config("third")),
        ]
        wf = SequentialWorkflow(agents)
        result = await wf.run("start")

        assert result.success is True
        assert len(result.steps) == 3
        assert result.steps[0].agent_name == "first"
        assert result.steps[1].agent_name == "second"
        assert result.steps[2].agent_name == "third"
        # Each step passes its output as input to the next
        assert "[first]" in result.steps[1].input_data
        assert "[second]" in result.steps[2].input_data

    async def test_stops_on_failure_by_default(self) -> None:
        agents = [
            EchoAgent(config=_make_config("good")),
            FailingAgent(config=_make_config("bad")),
            EchoAgent(config=_make_config("never_reached")),
        ]
        wf = SequentialWorkflow(agents)
        result = await wf.run("start")

        assert result.success is False
        assert result.error is not None
        assert "bad" in result.error
        # The third agent should never have run
        assert len(result.steps) == 2

    async def test_continue_on_error(self) -> None:
        agents = [
            EchoAgent(config=_make_config("ok")),
            FailingAgent(config=_make_config("fails")),
            EchoAgent(config=_make_config("still_runs")),
        ]
        wf = SequentialWorkflow(agents, continue_on_error=True)
        result = await wf.run("start")

        # Not all steps succeeded, so overall success is False
        assert result.success is False
        # But all three steps were attempted
        assert len(result.steps) == 3
        assert result.steps[1].status == "failed"

    async def test_empty_workflow_succeeds_vacuously(self) -> None:
        """A sequential workflow with no agents should return success with no steps."""
        wf = SequentialWorkflow([])
        result = await wf.run("anything")
        # No steps means the all() condition on an empty list is True
        assert result.success is True
        assert len(result.steps) == 0

    async def test_single_agent(self) -> None:
        wf = SequentialWorkflow([EchoAgent(config=_make_config("solo"))])
        result = await wf.run("hi")
        assert result.success is True
        assert result.final_output is not None
        assert "[solo]" in result.final_output.content


# ---------------------------------------------------------------------------
# ParallelWorkflow
# ---------------------------------------------------------------------------


class TestParallelWorkflow:
    async def test_runs_all_agents_concurrently(self) -> None:
        agents = [
            EchoAgent(config=_make_config("alpha")),
            EchoAgent(config=_make_config("beta")),
        ]
        wf = ParallelWorkflow(agents)
        result = await wf.run("shared input")

        assert result.success is True
        assert len(result.steps) == 2
        # Default aggregator concatenates outputs
        assert isinstance(result.final_output, str)
        assert "[alpha]" in result.final_output
        assert "[beta]" in result.final_output

    async def test_custom_aggregator(self) -> None:
        agents = [
            EchoAgent(config=_make_config("a")),
            EchoAgent(config=_make_config("b")),
        ]

        def count_aggregator(outputs: list[AgentMessage]) -> int:
            return len(outputs)

        wf = ParallelWorkflow(agents, aggregator=count_aggregator)
        result = await wf.run("test")
        assert result.final_output == 2

    async def test_partial_failure_still_succeeds(self) -> None:
        agents = [
            EchoAgent(config=_make_config("ok")),
            FailingAgent(config=_make_config("bad")),
        ]
        wf = ParallelWorkflow(agents)
        result = await wf.run("go")

        # ParallelWorkflow succeeds if *any* agent completed
        assert result.success is True
        completed = [s for s in result.steps if s.status == "completed"]
        assert len(completed) == 1

    async def test_max_concurrency(self) -> None:
        agents = [EchoAgent(config=_make_config(f"w{i}")) for i in range(5)]
        wf = ParallelWorkflow(agents, max_concurrency=2)
        result = await wf.run("data")
        assert result.success is True
        assert len(result.steps) == 5


# ---------------------------------------------------------------------------
# SupervisorWorkflow
# ---------------------------------------------------------------------------


class TestSupervisorWorkflow:
    async def test_supervisor_delegates_and_completes(self) -> None:
        worker = EchoAgent(config=_make_config("worker"))
        supervisor = SupervisorAgent(
            config=_make_config("boss"),
            delegate_to="worker",
        )
        wf = SupervisorWorkflow(supervisor=supervisor, workers=[worker], max_rounds=5)
        result = await wf.run("do the thing")

        assert result.success is True
        assert "DONE" in result.final_output.content.upper()
        # Should have at least supervisor + worker + supervisor steps
        assert len(result.steps) >= 2

    async def test_supervisor_routing_extracts_worker_name(self) -> None:
        """The supervisor's _extract_worker_assignment should find worker names in text."""
        worker_a = EchoAgent(config=_make_config("alice"))
        worker_b = EchoAgent(config=_make_config("bob"))
        supervisor = SupervisorAgent(
            config=_make_config("manager"),
            delegate_to="alice",
        )
        wf = SupervisorWorkflow(supervisor=supervisor, workers=[worker_a, worker_b])

        assigned = wf._extract_worker_assignment("Please delegate to alice for research")
        assert assigned == "alice"

        assigned_none = wf._extract_worker_assignment("no known agent here")
        assert assigned_none is None

    async def test_max_rounds_exceeded(self) -> None:
        """If supervisor never says DONE and keeps delegating, max_rounds is hit."""

        class NeverDoneSupervisor(BaseAgent):
            async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
                return AgentMessage(
                    role="assistant",
                    content="delegate to worker again",
                    name=self.name,
                )

        worker = EchoAgent(config=_make_config("worker"))
        supervisor = NeverDoneSupervisor(config=_make_config("looper"))
        wf = SupervisorWorkflow(supervisor=supervisor, workers=[worker], max_rounds=3)
        result = await wf.run("infinite task")

        assert result.success is False
        assert "Max rounds" in (result.error or "")


# ---------------------------------------------------------------------------
# SwarmWorkflow
# ---------------------------------------------------------------------------


class TestSwarmWorkflow:
    async def test_handoff_chain(self) -> None:
        """Agents hand off through a chain: triage -> researcher -> done."""
        triage = HandoffAgent(config=_make_config("triage"), handoff_to="researcher")
        researcher = HandoffAgent(config=_make_config("researcher"))  # no handoff = done
        wf = SwarmWorkflow(agents=[triage, researcher], entry_agent="triage")
        result = await wf.run("user question")

        assert result.success is True
        assert len(result.steps) == 2
        assert result.steps[0].agent_name == "triage"
        assert result.steps[1].agent_name == "researcher"

    async def test_single_agent_no_handoff(self) -> None:
        agent = HandoffAgent(config=_make_config("solo"))
        wf = SwarmWorkflow(agents=[agent], entry_agent="solo")
        result = await wf.run("simple question")

        assert result.success is True
        assert len(result.steps) == 1

    async def test_invalid_entry_agent_raises(self) -> None:
        agent = EchoAgent(config=_make_config("a"))
        with pytest.raises(ValueError, match="Entry agent"):
            SwarmWorkflow(agents=[agent], entry_agent="nonexistent")

    def test_extract_handoff_finds_target(self) -> None:
        agents = [
            EchoAgent(config=_make_config("alpha")),
            EchoAgent(config=_make_config("beta")),
        ]
        wf = SwarmWorkflow(agents=agents)
        assert wf._extract_handoff("some text\nHANDOFF: beta\nmore") == "beta"
        assert wf._extract_handoff("HANDOFF: alpha") == "alpha"

    def test_extract_handoff_returns_none_for_unknown(self) -> None:
        agents = [EchoAgent(config=_make_config("a"))]
        wf = SwarmWorkflow(agents=agents)
        assert wf._extract_handoff("no handoff signal here") is None
        assert wf._extract_handoff("HANDOFF: nonexistent") is None

    async def test_max_rounds_exceeded(self) -> None:
        """Circular handoffs should be stopped by max_rounds."""
        a = HandoffAgent(config=_make_config("a"), handoff_to="b")
        b = HandoffAgent(config=_make_config("b"), handoff_to="a")
        wf = SwarmWorkflow(agents=[a, b], entry_agent="a", max_rounds=4)
        result = await wf.run("loop")

        assert result.success is False
        assert "Max rounds" in (result.error or "")
        assert len(result.steps) == 4

    async def test_done_signal_in_content(self) -> None:
        """An agent that includes DONE in its output terminates the swarm."""

        class DoneAgent(BaseAgent):
            async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
                return AgentMessage(
                    role="assistant",
                    content="Task is DONE.",
                    name=self.name,
                )

        agent = DoneAgent(config=_make_config("finisher"))
        wf = SwarmWorkflow(agents=[agent], entry_agent="finisher")
        result = await wf.run("go")
        assert result.success is True
        assert result.metadata.get("rounds") == 1


# ---------------------------------------------------------------------------
# Workflow get_agent / context manager
# ---------------------------------------------------------------------------


class TestWorkflowUtilities:
    def test_get_agent_found(self) -> None:
        agents = [EchoAgent(config=_make_config("x"))]
        wf = SequentialWorkflow(agents)
        assert wf.get_agent("x").name == "x"

    def test_get_agent_not_found(self) -> None:
        wf = SequentialWorkflow([EchoAgent(config=_make_config("x"))])
        with pytest.raises(KeyError, match="not found"):
            wf.get_agent("missing")

    async def test_workflow_context_manager(self) -> None:
        agent = EchoAgent(config=_make_config("ctx"))
        wf = SequentialWorkflow([agent])
        async with wf:
            assert agent._is_initialized is True
        assert agent._is_initialized is False
