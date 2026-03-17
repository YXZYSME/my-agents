# Agent Development

This guide covers everything you need to create, configure, and test custom agents in the Agentic Monorepo Template.

## The BaseAgent Interface

All agents extend `BaseAgent`, defined in `agents/base.py`. The base class provides a standard lifecycle and conversation management interface that works across all supported frameworks.

### Core Classes

**`AgentConfig`** -- A Pydantic model holding agent configuration:

```python
class AgentConfig(BaseModel):
    name: str                              # Unique agent identifier
    description: str = ""                  # Human-readable description
    model: str = "gpt-4o"                  # LLM model to use
    temperature: float = 0.0               # Sampling temperature
    max_tokens: int = 4096                 # Max output tokens
    system_prompt: str = ""                # System prompt text
    tools: list[str] = []                  # Tool names this agent can use
    metadata: dict[str, Any] = {}          # Arbitrary additional config
```

**`AgentMessage`** -- A Pydantic model for conversation messages:

```python
class AgentMessage(BaseModel):
    role: str                              # "system", "user", "assistant", "tool"
    content: str                           # Message text
    name: str | None = None                # Agent or tool name
    tool_call_id: str | None = None        # For tool response messages
    metadata: dict[str, Any] = {}          # Arbitrary metadata
```

**`BaseAgent`** -- The abstract base class:

| Method | Description |
|---|---|
| `__init__(config)` | Stores config, initializes conversation history |
| `setup()` | Async hook for resource initialization (override to connect to APIs, load models, etc.) |
| `teardown()` | Async hook for cleanup (override to close connections, flush caches, etc.) |
| `run(input_data)` | **Abstract** -- your agent's core logic. Accepts `str` or `dict`, returns `AgentMessage` |
| `add_message(role, content)` | Append a message to conversation history |
| `clear_history()` | Reset conversation history |
| `__aenter__` / `__aexit__` | Context manager support -- calls `setup()` and `teardown()` automatically |

## Agent Directory Structure

Every agent lives in its own subdirectory under `agents/`:

```
agents/
├── base.py              # BaseAgent (do not modify unless necessary)
├── __init__.py
├── researcher/
│   ├── __init__.py      # Exports ResearcherAgent
│   ├── agent.py         # ResearcherAgent(BaseAgent)
│   ├── prompts.py       # System prompt constants
│   └── config.yaml      # Agent defaults
├── coder/
│   ├── __init__.py
│   ├── agent.py
│   ├── prompts.py
│   └── config.yaml
└── reviewer/
    ├── __init__.py
    ├── agent.py
    ├── prompts.py
    └── config.yaml
```

### File Responsibilities

**`agent.py`** -- Contains the agent class that extends `BaseAgent`. This is where you implement `run()` and any helper methods. The class should:

- Accept an optional `AgentConfig` and provide sensible defaults.
- Implement `run()` to process input and return an `AgentMessage`.
- Use `self.add_message()` to maintain conversation history.
- Log meaningful events using the `logging` module.

**`prompts.py`** -- Contains system prompt constants and prompt templates as module-level strings. Keeping prompts separate from logic makes them easy to iterate on and review. Use triple-quoted strings with clear section headers.

**`config.yaml`** -- Declares the agent's default configuration as YAML:

```yaml
name: my_agent
description: What this agent does
model: gpt-4o
temperature: 0.0
max_tokens: 4096
tools:
  - web_search
  - file_manager
settings:
  custom_param_1: value1
  custom_param_2: 42
```

**`__init__.py`** -- Exports the agent class for clean imports:

```python
from agents.my_agent.agent import MyAgent

__all__ = ["MyAgent"]
```

## Using the Scaffolding Command

The fastest way to create a new agent is with the `make new-agent` command:

```bash
make new-agent NAME=planner
```

This runs `scripts/new_agent.py` and generates the full directory structure at `agents/planner/` with template files ready for customization:

- `agents/planner/__init__.py`
- `agents/planner/agent.py` -- Skeleton `PlannerAgent` class
- `agents/planner/prompts.py` -- Placeholder system prompt
- `agents/planner/config.yaml` -- Default configuration

After scaffolding, edit the generated files to implement your agent's behavior.

## Example: Building a Planner Agent

Here is a complete example of creating a planning agent from scratch.

### Step 1: Create the Prompts

```python
# agents/planner/prompts.py
"""System prompts for the planner agent."""

from __future__ import annotations

PLANNER_SYSTEM_PROMPT = """\
You are a Planning Agent that breaks down complex tasks into actionable steps.

## Capabilities
- Analyze complex tasks and identify subtasks
- Estimate effort and dependencies for each subtask
- Prioritize steps based on dependencies and impact
- Assign subtasks to appropriate specialist agents

## Instructions
1. Read the task description carefully
2. Identify distinct subtasks required to complete the work
3. Determine dependencies between subtasks
4. Order subtasks in a logical execution sequence
5. For each subtask, specify which specialist agent should handle it

## Output Format
Return a structured plan as:
- **Goal**: One-sentence summary of the overall objective
- **Steps**: Numbered list of steps with:
  - Description of the subtask
  - Assigned agent (researcher, coder, reviewer)
  - Dependencies (step numbers this depends on)
  - Estimated complexity (low, medium, high)
- **Success Criteria**: How to verify the task is complete

## Constraints
- Maximum 10 steps per plan
- Each step must be independently actionable
- Always include a review step as the final stage
"""

PLAN_REFINEMENT_PROMPT = """\
Given the following execution results, refine the remaining plan:

Completed steps:
{completed_steps}

Remaining steps:
{remaining_steps}

Adjust the plan based on what has been learned so far.
"""
```

### Step 2: Create the Agent

```python
# agents/planner/agent.py
"""Planner agent implementation."""

from __future__ import annotations

import logging
from typing import Any

from agents.base import AgentConfig, AgentMessage, BaseAgent
from agents.planner.prompts import PLANNER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class PlannerAgent(BaseAgent):
    """Agent specialized in task decomposition and planning.

    Breaks complex tasks into ordered subtasks with agent assignments,
    dependency tracking, and effort estimates.
    """

    def __init__(
        self,
        config: AgentConfig | None = None,
        *,
        max_steps: int = 10,
    ) -> None:
        if config is None:
            config = AgentConfig(
                name="planner",
                description="Task decomposition and planning agent",
                system_prompt=PLANNER_SYSTEM_PROMPT,
                tools=["file_manager"],
            )
        super().__init__(config)
        self.max_steps = max_steps

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        """Create an execution plan for a complex task.

        Args:
            input_data: Task description string, or dict with 'task'
                and optional 'constraints' keys.

        Returns:
            AgentMessage containing the structured plan.
        """
        if isinstance(input_data, str):
            task = input_data
            constraints: list[str] = []
        else:
            task = input_data.get("task", "")
            constraints = input_data.get("constraints", [])

        logger.info("Planning task: %s", task)
        self.add_message("user", task)

        # Build the planning prompt
        plan_prompt = self._build_plan_prompt(task, constraints)

        # In production, this is where you call your LLM.
        # The template structure allows you to plug in any provider.
        result = AgentMessage(
            role="assistant",
            content=plan_prompt,
            name=self.name,
            metadata={
                "task": task,
                "max_steps": self.max_steps,
                "constraints": constraints,
            },
        )

        self.add_message("assistant", result.content)
        return result

    def _build_plan_prompt(self, task: str, constraints: list[str]) -> str:
        """Build a planning prompt from task and constraints.

        Args:
            task: The task to plan.
            constraints: Optional constraints on the plan.

        Returns:
            Formatted planning prompt string.
        """
        parts = [f"Task: {task}"]
        if constraints:
            parts.append("Constraints:")
            for c in constraints:
                parts.append(f"  - {c}")
        parts.append(f"Max steps: {self.max_steps}")
        return "\n".join(parts)
```

### Step 3: Create the Config

```yaml
# agents/planner/config.yaml
name: planner
description: Task decomposition and planning agent
model: gpt-4o
temperature: 0.2
max_tokens: 4096
tools:
  - file_manager
settings:
  max_steps: 10
  include_effort_estimates: true
  include_dependencies: true
```

### Step 4: Create the Init Module

```python
# agents/planner/__init__.py
"""Planner agent — task decomposition and planning."""

from __future__ import annotations

from agents.planner.agent import PlannerAgent

__all__ = ["PlannerAgent"]
```

### Step 5: Use the Agent

```python
import asyncio
from agents.planner import PlannerAgent

async def main():
    planner = PlannerAgent(max_steps=8)

    async with planner:
        result = await planner.run(
            "Build a REST API for user management with authentication, "
            "CRUD endpoints, and integration tests"
        )
        print(result.content)

asyncio.run(main())
```

## Integrating with LLM Providers

The base template provides the structure for agent logic but leaves the actual LLM call to you. Here is how to wire up an agent to OpenAI:

```python
import os
from openai import AsyncOpenAI

class PlannerAgent(BaseAgent):
    """Planner with real LLM integration."""

    async def setup(self) -> None:
        """Initialize the OpenAI client."""
        await super().setup()
        self.client = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        task = input_data if isinstance(input_data, str) else input_data.get("task", "")
        self.add_message("user", task)

        messages = [
            {"role": "system", "content": self.config.system_prompt},
            *[{"role": m.role, "content": m.content} for m in self.conversation_history],
        ]

        response = await self.client.chat.completions.create(
            model=self.config.model,
            messages=messages,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )

        content = response.choices[0].message.content or ""
        result = AgentMessage(
            role="assistant",
            content=content,
            name=self.name,
            metadata={
                "model": self.config.model,
                "usage": {
                    "input_tokens": response.usage.prompt_tokens,
                    "output_tokens": response.usage.completion_tokens,
                },
            },
        )

        self.add_message("assistant", content)
        return result
```

## Adding Tools to an Agent

Agents declare their available tools in `config.yaml` via the `tools` list. To actually bind tools at runtime, load the corresponding `BaseTool` instances and pass them during LLM calls:

```python
from tools.web_search import WebSearchTool
from tools.file_manager import FileManagerTool

class ResearcherAgent(BaseAgent):

    async def setup(self) -> None:
        await super().setup()
        self.tool_instances = {
            "web_search": WebSearchTool(),
            "file_manager": FileManagerTool(),
        }

    def get_tool_schemas(self) -> list[dict]:
        """Get OpenAI-compatible tool schemas for all agent tools."""
        return [
            tool.to_openai_schema()
            for name, tool in self.tool_instances.items()
            if name in self.config.tools
        ]

    async def handle_tool_call(self, tool_name: str, arguments: dict) -> str:
        """Execute a tool call and return the result."""
        tool = self.tool_instances.get(tool_name)
        if tool is None:
            return f"Error: Unknown tool '{tool_name}'"
        result = await tool.execute(**arguments)
        return str(result.output) if result.success else f"Error: {result.error}"
```

## Testing Agents

Write tests using pytest with async support. The project uses `pytest-asyncio` with `asyncio_mode = "auto"`:

```python
# tests/test_planner_agent.py
from agents.planner import PlannerAgent


async def test_planner_creates_plan():
    agent = PlannerAgent(max_steps=5)
    async with agent:
        result = await agent.run("Build a REST API")
        assert result.role == "assistant"
        assert result.name == "planner"
        assert "REST API" in result.content


async def test_planner_respects_max_steps():
    agent = PlannerAgent(max_steps=3)
    result = await agent.run("Complex task")
    assert agent.max_steps == 3


async def test_planner_maintains_history():
    agent = PlannerAgent()
    await agent.run("First task")
    await agent.run("Second task")
    assert len(agent.conversation_history) == 4  # 2 user + 2 assistant
    agent.clear_history()
    assert len(agent.conversation_history) == 0
```

Run tests:

```bash
make test
```

## Code Conventions

Follow these conventions when writing agents (enforced by `make lint`):

- Add `from __future__ import annotations` at the top of every Python file.
- Add type hints to all function signatures.
- Write docstrings on all public classes and methods.
- Use `structlog` or the standard `logging` module for log output.
- Keep line length under 99 characters (ruff enforced).
- Sort imports with ruff's isort integration.

Before committing:

```bash
make format   # Auto-format
make lint     # Verify lint + types pass
make test     # Verify tests pass
```

## Next Steps

- [Workflow Patterns](workflow-patterns.md) -- Learn how to orchestrate multiple agents together.
- [Skill Development](skill-development.md) -- Create reusable skills that agents can load dynamically.
- [Architecture](architecture.md) -- Understand how agents fit into the broader system.
