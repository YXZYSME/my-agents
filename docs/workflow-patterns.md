# Workflow Patterns

Workflows orchestrate multiple agents to accomplish complex tasks. The Agentic Monorepo Template provides four built-in patterns, each suited to different coordination requirements.

This guide explains each pattern, when to use it, and how to implement it with working code examples.

## Pattern Overview

| Pattern | Class | Topology | Best For | Complexity |
|---|---|---|---|---|
| Sequential | `SequentialWorkflow` | Chain | Step-by-step pipelines | Low |
| Parallel | `ParallelWorkflow` | Fan-out/Fan-in | Independent subtasks | Medium |
| Supervisor | `SupervisorWorkflow` | Hub-and-spoke | Dynamic task delegation | High |
| Swarm | `SwarmWorkflow` | Peer-to-peer | Conversational handoffs | High |

```mermaid
graph LR
    subgraph Sequential
        A1[Agent A] --> A2[Agent B] --> A3[Agent C]
    end

    subgraph Parallel
        B0[Input] --> B1[Agent A]
        B0 --> B2[Agent B]
        B0 --> B3[Agent C]
        B1 --> B4[Aggregator]
        B2 --> B4
        B3 --> B4
    end

    subgraph Supervisor
        C0[Supervisor] -->|delegate| C1[Worker A]
        C0 -->|delegate| C2[Worker B]
        C1 -->|report| C0
        C2 -->|report| C0
    end

    subgraph Swarm
        D1[Agent A] -->|handoff| D2[Agent B]
        D2 -->|handoff| D3[Agent C]
    end
```

## Common Data Structures

All workflows share these Pydantic models:

**`WorkflowStep`** -- Tracks execution of a single agent:

```python
class WorkflowStep(BaseModel):
    agent_name: str                        # Which agent ran
    input_data: Any                        # What the agent received
    output: AgentMessage | None = None     # What the agent produced
    status: str = "pending"                # pending, running, completed, failed
    metadata: dict[str, Any] = {}
```

**`WorkflowResult`** -- The final output of a workflow:

```python
class WorkflowResult(BaseModel):
    success: bool                          # Overall success status
    steps: list[WorkflowStep] = []         # Full execution trace
    final_output: Any = None               # The last meaningful output
    error: str | None = None               # Error message if failed
    metadata: dict[str, Any] = {}          # Execution metadata
```

---

## Sequential Workflow

The simplest pattern -- agents execute one after another, each receiving the previous agent's output as input.

### When to Use

- Research then draft then review pipelines
- Data collection then processing then reporting
- Any task with clear sequential dependencies

### Constructor Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `agents` | `list[BaseAgent]` | Required | Agents in execution order |
| `name` | `str` | `"sequential"` | Workflow name for logging |
| `continue_on_error` | `bool` | `False` | If `True`, skip failed agents and continue |

### Implementation

```python
from agents.researcher import ResearcherAgent
from agents.coder import CoderAgent
from agents.reviewer import ReviewerAgent
from workflows.sequential import SequentialWorkflow

researcher = ResearcherAgent()
coder = CoderAgent()
reviewer = ReviewerAgent()

workflow = SequentialWorkflow(
    agents=[researcher, coder, reviewer],
    name="research-code-review",
)

async with workflow:
    result = await workflow.run(
        "Build a REST API for user management with JWT authentication"
    )

print(f"Success: {result.success}")
for step in result.steps:
    print(f"  [{step.agent_name}] {step.status}")
```

### Error Handling

By default, a failed step halts the pipeline. With `continue_on_error=True`, failed steps are recorded and the next agent receives the last successful output.

---

## Parallel Workflow

Fan-out work to multiple agents simultaneously, then aggregate results.

### When to Use

- Independent research across multiple topics
- Parallel code analysis (lint, type-check, test)
- Any task where subtasks do not depend on each other
- Reducing total latency by running slow operations concurrently

### Constructor Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `agents` | `list[BaseAgent]` | Required | Agents to run concurrently |
| `name` | `str` | `"parallel"` | Workflow name for logging |
| `aggregator` | `Callable` | Concatenation | Function to combine agent outputs |
| `max_concurrency` | `int \| None` | `None` (unlimited) | Maximum simultaneous agents |

### Implementation

```python
from agents.researcher import ResearcherAgent
from agents.base import AgentMessage
from workflows.parallel import ParallelWorkflow


def synthesize_research(outputs: list[AgentMessage]) -> str:
    """Custom aggregator that synthesizes multiple research findings."""
    combined = []
    for i, msg in enumerate(outputs, 1):
        combined.append(f"## Perspective {i}\n{msg.content}")
    return "\n\n".join(combined)


researchers = [
    ResearcherAgent(search_depth=3),
    ResearcherAgent(search_depth=5),
    ResearcherAgent(search_depth=10),
]

workflow = ParallelWorkflow(
    agents=researchers,
    aggregator=synthesize_research,
    max_concurrency=3,
    name="multi-angle-research",
)

async with workflow:
    result = await workflow.run("Compare LangGraph, AutoGen, and CrewAI")

print(f"Agents completed: {sum(1 for s in result.steps if s.status == 'completed')}")
```

### Concurrency Control

Use `max_concurrency` to limit simultaneous agents. This is important when agents make API calls with rate limits:

```python
# Run at most 2 agents at a time
workflow = ParallelWorkflow(agents=five_agents, max_concurrency=2)
```

---

## Supervisor Workflow

A central supervisor agent delegates tasks to worker agents. The supervisor decides which worker to invoke next based on the current state, continuing until it signals completion.

### When to Use

- Complex tasks requiring dynamic task decomposition
- Situations where the next step depends on the result of the previous step
- Teams with a clear hierarchy (manager/workers)
- Tasks that need iterative refinement with multiple specialists

### Constructor Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `supervisor` | `BaseAgent` | Required | The coordinating agent |
| `workers` | `list[BaseAgent]` | Required | Specialist worker agents |
| `name` | `str` | `"supervisor"` | Workflow name for logging |
| `max_rounds` | `int` | `10` | Maximum supervisor-worker cycles |

### Communication Protocol

- **Delegation**: The supervisor mentions a worker's name in its response. The workflow extracts the first matching worker name and delegates to them.
- **Completion**: The supervisor includes the word `DONE` (case-insensitive) to signal task completion.

### Implementation

```python
from agents.base import AgentConfig, AgentMessage, BaseAgent
from agents.researcher import ResearcherAgent
from agents.coder import CoderAgent
from agents.reviewer import ReviewerAgent
from workflows.supervisor import SupervisorWorkflow


class ManagerAgent(BaseAgent):
    """Supervisor that coordinates the team."""

    async def run(self, input_data):
        prompt = input_data if isinstance(input_data, str) else str(input_data)
        # In production, call an LLM to decide the next action.
        return AgentMessage(role="assistant", content=prompt, name=self.name)


manager = ManagerAgent(AgentConfig(
    name="manager",
    description="Coordinates the development team",
))

workflow = SupervisorWorkflow(
    supervisor=manager,
    workers=[ResearcherAgent(), CoderAgent(), ReviewerAgent()],
    name="dev-team",
    max_rounds=8,
)

async with workflow:
    result = await workflow.run("Build and test a new feature")

print(f"Success: {result.success}")
print(f"Rounds: {result.metadata.get('rounds', 'N/A')}")
```

### Max Rounds Safety

The `max_rounds` parameter prevents infinite loops. If the supervisor does not signal `DONE` within the limit, the workflow returns with `success=False`.

---

## Swarm Workflow

Agents collaborate as peers, handing off tasks to each other without a central coordinator. Each agent decides which peer should handle the task next.

### When to Use

- Customer support with specialized agents
- Multi-domain assistants (technical, billing, general)
- Conversational systems where context should transfer between agents
- Open-ended tasks where the best path is not known in advance

### Constructor Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `agents` | `list[BaseAgent]` | Required | All participating agents |
| `entry_agent` | `str \| None` | First agent's name | Which agent receives the initial input |
| `name` | `str` | `"swarm"` | Workflow name for logging |
| `max_rounds` | `int` | `15` | Maximum handoffs before timeout |

### Handoff Protocol

Agents communicate using two signals embedded in their output text:

| Signal | Format | Meaning |
|---|---|---|
| Handoff | `HANDOFF: agent_name` | Pass the task to the named agent |
| Completion | `DONE` | The task is complete, stop the swarm |

If an agent's output contains neither signal, the workflow treats it as implicit completion.

### Implementation

```python
from agents.base import AgentConfig, AgentMessage, BaseAgent
from workflows.swarm import SwarmWorkflow


class TriageAgent(BaseAgent):
    async def run(self, input_data):
        text = input_data if isinstance(input_data, str) else str(input_data)
        return AgentMessage(
            role="assistant",
            content=f"Analyzing: {text}\nHANDOFF: researcher",
            name=self.name,
        )

class ResearchAgent(BaseAgent):
    async def run(self, input_data):
        text = input_data if isinstance(input_data, str) else str(input_data)
        return AgentMessage(
            role="assistant",
            content=f"Research complete.\nHANDOFF: coder",
            name=self.name,
        )

class ImplementAgent(BaseAgent):
    async def run(self, input_data):
        text = input_data if isinstance(input_data, str) else str(input_data)
        return AgentMessage(
            role="assistant",
            content=f"Implementation complete.\nDONE",
            name=self.name,
        )


workflow = SwarmWorkflow(
    agents=[
        TriageAgent(AgentConfig(name="triage", description="Routing")),
        ResearchAgent(AgentConfig(name="researcher", description="Research")),
        ImplementAgent(AgentConfig(name="coder", description="Code")),
    ],
    entry_agent="triage",
    name="support-swarm",
)

async with workflow:
    result = await workflow.run("User reports a bug in the API")

print(f"Rounds: {result.metadata.get('rounds')}")
for step in result.steps:
    print(f"  {step.agent_name} -> {step.status}")
```

---

## Choosing the Right Pattern

Use this decision tree:

```
Is there a natural ordering between steps?
+-- Yes: Do steps depend on previous outputs?
|   +-- Yes --> Sequential Workflow
|   +-- No  --> Parallel Workflow
+-- No: Is there a clear coordinator?
    +-- Yes --> Supervisor Workflow
    +-- No  --> Swarm Workflow
```

### Comparison Table

| Criterion | Sequential | Parallel | Supervisor | Swarm |
|---|---|---|---|---|
| **Latency** | Sum of all steps | Max of all steps | Variable | Variable |
| **Determinism** | High | High | Medium | Low |
| **Error isolation** | Stops pipeline | Partial results | Supervisor retries | Stops chain |
| **Agent autonomy** | None | None | Workers follow supervisor | Full |

---

## Combining Patterns

Workflows can be nested and composed. Run them sequentially in your application code:

```python
async def full_pipeline(task: str) -> str:
    # Step 1: Parallel research
    research_result = await ParallelWorkflow(
        agents=researchers,
        aggregator=synthesize,
    ).run(task)

    # Step 2: Sequential code + review
    dev_result = await SequentialWorkflow(
        agents=[coder, reviewer],
    ).run(research_result.final_output)

    return dev_result.final_output
```

## Creating Custom Workflows

Extend `BaseWorkflow` for your own patterns:

```python
from workflows.base import BaseWorkflow, WorkflowResult, WorkflowStep


class ConditionalWorkflow(BaseWorkflow):
    """Route to different agents based on input classification."""

    async def run(self, input_data):
        self.steps.clear()

        # Step 1: Classify input
        classifier = self.get_agent("classifier")
        classification = await classifier.run(input_data)
        self.steps.append(WorkflowStep(
            agent_name="classifier",
            input_data=input_data,
            output=classification,
            status="completed",
        ))

        # Step 2: Route based on classification
        target = "tech_agent" if "technical" in classification.content.lower() else "general_agent"
        agent = self.get_agent(target)
        result = await agent.run(input_data)
        self.steps.append(WorkflowStep(
            agent_name=target,
            input_data=input_data,
            output=result,
            status="completed",
        ))

        return WorkflowResult(
            success=True,
            steps=self.steps,
            final_output=result,
        )
```

## Using Memory with Workflows

Workflows integrate with the memory layer to share state between agents:

```python
from memory.shared_state import SharedState

state = SharedState(namespace="my-workflow")

# Agent A stores findings
await state.set("research_findings", findings, agent="researcher")

# Agent B reads them
findings = await state.get("research_findings")

# Subscribe to changes
async def on_update(key, value):
    print(f"State updated: {key}")

await state.subscribe("research_findings", on_update)
```

## Next Steps

- [Agent Development](agent-development.md) -- Build the agents that participate in workflows.
- [Deployment](deployment.md) -- Run workflows in production with proper monitoring.
- [Safety: Throttle](safety/THROTTLE.md) -- Configure rate limits for workflow execution.
