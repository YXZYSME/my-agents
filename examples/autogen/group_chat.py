"""AutoGen multi-agent group chat.

Demonstrates a group chat with multiple specialized agents working
together. Uses RoundRobinGroupChat for turn management.

Usage:
    python -m examples.autogen.group_chat
"""

from __future__ import annotations

import asyncio
import os

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import MaxMessageTermination, TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv


async def main() -> None:
    """Run a multi-agent group chat."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    model_client = OpenAIChatCompletionClient(model="gpt-4o")

    # Product Manager — defines requirements
    pm = AssistantAgent(
        name="product_manager",
        model_client=model_client,
        system_message=(
            "You are a Product Manager. Define clear requirements and user stories "
            "for the team. Focus on what needs to be built and why. Keep responses concise."
        ),
    )

    # Architect — designs the solution
    architect = AssistantAgent(
        name="architect",
        model_client=model_client,
        system_message=(
            "You are a Software Architect. Design technical solutions based on the "
            "PM's requirements. Propose architecture, tech stack, and data models. "
            "Keep responses focused and technical."
        ),
    )

    # Developer — implements the solution
    developer = AssistantAgent(
        name="developer",
        model_client=model_client,
        system_message=(
            "You are a Senior Developer. Write clean, typed Python code based on "
            "the architect's design. Include type hints and docstrings. "
            "When implementation is complete, say 'TERMINATE'."
        ),
    )

    # Terminate when developer says TERMINATE or after 10 messages
    termination = TextMentionTermination("TERMINATE") | MaxMessageTermination(
        max_messages=10
    )

    team = RoundRobinGroupChat(
        participants=[pm, architect, developer],
        termination_condition=termination,
    )

    print("=== AutoGen Group Chat ===\n")

    task = "Build a simple key-value store API with GET, SET, and DELETE operations."
    print(f"Task: {task}\n")

    result = await team.run(task=task)

    print("--- Group Chat ---")
    for message in result.messages:
        print(f"[{message.source}] {message.content[:400]}")
        print()

    await model_client.close()


if __name__ == "__main__":
    asyncio.run(main())
