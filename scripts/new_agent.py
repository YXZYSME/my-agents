"""Scaffold a new agent directory with boilerplate files.

Usage:
    python scripts/new_agent.py <agent_name>
    make new-agent NAME=<agent_name>
"""

from __future__ import annotations

import sys
from pathlib import Path

AGENT_INIT_TEMPLATE = '''"""{title} agent."""

from __future__ import annotations

from agents.{name}.agent import {class_name}Agent

__all__ = ["{class_name}Agent"]
'''

AGENT_PY_TEMPLATE = '''"""{title} agent implementation."""

from __future__ import annotations

import logging
from typing import Any

from agents.base import AgentConfig, AgentMessage, BaseAgent
from agents.{name}.prompts import {upper}_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class {class_name}Agent(BaseAgent):
    """{title} agent.

    Customize this agent for your specific use case.
    """

    def __init__(self, config: AgentConfig | None = None) -> None:
        if config is None:
            config = AgentConfig(
                name="{name}",
                description="{title} agent",
                system_prompt={upper}_SYSTEM_PROMPT,
            )
        super().__init__(config)

    async def run(self, input_data: str | dict[str, Any]) -> AgentMessage:
        """Execute the agent's main logic.

        Args:
            input_data: Input for the agent.

        Returns:
            AgentMessage with the response.
        """
        query = input_data if isinstance(input_data, str) else str(input_data)
        logger.info("[%s] Processing: %s", self.name, query[:100])

        self.add_message("user", query)

        result = AgentMessage(
            role="assistant",
            content=f"Processed: {{query}}",
            name=self.name,
        )
        self.add_message("assistant", result.content)
        return result
'''

PROMPTS_TEMPLATE = '''"""{title} agent system prompts."""

from __future__ import annotations

{upper}_SYSTEM_PROMPT = """\\
You are a {title} Agent.

## Capabilities
- Describe what this agent can do

## Instructions
1. Step-by-step instructions for the agent
2. Add more as needed

## Output Format
Describe expected output format.

## Constraints
- List any constraints
"""
'''

CONFIG_TEMPLATE = """name: {name}
description: {title} agent
model: gpt-4o
temperature: 0.0
max_tokens: 4096
tools: []
settings: {{}}
"""


def scaffold_agent(name: str) -> None:
    """Create a new agent directory with boilerplate files.

    Args:
        name: Agent name (snake_case).
    """
    agent_dir = Path("agents") / name
    if agent_dir.exists():
        print(f"Error: Agent directory already exists: {agent_dir}")
        sys.exit(1)

    class_name = name.replace("_", " ").title().replace(" ", "")
    title = name.replace("_", " ").title()
    upper = name.upper()

    agent_dir.mkdir(parents=True)

    (agent_dir / "__init__.py").write_text(
        AGENT_INIT_TEMPLATE.format(name=name, class_name=class_name, title=title)
    )
    (agent_dir / "agent.py").write_text(
        AGENT_PY_TEMPLATE.format(
            name=name, class_name=class_name, title=title, upper=upper
        )
    )
    (agent_dir / "prompts.py").write_text(
        PROMPTS_TEMPLATE.format(title=title, upper=upper)
    )
    (agent_dir / "config.yaml").write_text(
        CONFIG_TEMPLATE.format(name=name, title=title)
    )

    print(f"Created agent: {agent_dir}/")
    print(f"  __init__.py  — Module exports")
    print(f"  agent.py     — {class_name}Agent implementation")
    print(f"  prompts.py   — System prompts")
    print(f"  config.yaml  — Agent configuration")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/new_agent.py <agent_name>")
        print("Example: python scripts/new_agent.py planner")
        sys.exit(1)

    scaffold_agent(sys.argv[1])
