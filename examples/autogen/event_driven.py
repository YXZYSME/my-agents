"""AutoGen event-driven pattern using the Core API.

Demonstrates the lower-level event-driven architecture of AutoGen
for custom agent communication patterns.

Usage:
    python -m examples.autogen.event_driven
"""

from __future__ import annotations

import asyncio
import os

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import MaxMessageTermination
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_agentchat.ui import Console
from autogen_ext.models.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv


async def main() -> None:
    """Run an event-driven multi-agent system with streaming output."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    model_client = OpenAIChatCompletionClient(model="gpt-4o")

    # Define agents with distinct roles
    planner = AssistantAgent(
        name="planner",
        model_client=model_client,
        system_message=(
            "You are a planning agent. Break down tasks into clear, numbered steps. "
            "Be concise and actionable. Do not implement — just plan."
        ),
    )

    executor = AssistantAgent(
        name="executor",
        model_client=model_client,
        system_message=(
            "You are an execution agent. Take the plan and implement each step. "
            "Write actual Python code when needed. Be thorough but concise."
        ),
    )

    reviewer = AssistantAgent(
        name="reviewer",
        model_client=model_client,
        system_message=(
            "You are a review agent. Evaluate the executor's work for correctness "
            "and completeness. If everything looks good, say 'TERMINATE'. "
            "Otherwise, provide specific feedback."
        ),
    )

    # Create team with streaming support
    termination = MaxMessageTermination(max_messages=9)
    team = RoundRobinGroupChat(
        participants=[planner, executor, reviewer],
        termination_condition=termination,
    )

    print("=== AutoGen Event-Driven Pattern ===\n")

    task = "Create a Python function that validates email addresses using regex, with unit tests."
    print(f"Task: {task}\n")

    # Stream the conversation using Console for real-time output
    stream = team.run_stream(task=task)
    await Console(stream)

    await model_client.close()


if __name__ == "__main__":
    asyncio.run(main())
