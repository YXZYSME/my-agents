"""AutoGen two-agent chat — basic conversation between agents.

Demonstrates the simplest AutoGen pattern: an AssistantAgent conversing
with another agent. Uses the AG2 (autogen-agentchat >= 0.4) API.

Usage:
    python -m examples.autogen.two_agent_chat
"""

from __future__ import annotations

import asyncio
import os

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import MaxMessageTermination
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_ext.models.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv


async def main() -> None:
    """Run a two-agent conversation."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    model_client = OpenAIChatCompletionClient(model="gpt-4o")

    # Create a primary assistant agent
    assistant = AssistantAgent(
        name="assistant",
        model_client=model_client,
        system_message=(
            "You are a helpful AI assistant. Provide clear, concise answers. "
            "When you have fully answered the question, end with 'TERMINATE'."
        ),
    )

    # Create a critic agent that evaluates responses
    critic = AssistantAgent(
        name="critic",
        model_client=model_client,
        system_message=(
            "You are a constructive critic. Review the assistant's response for "
            "accuracy and completeness. If the answer is good, say 'TERMINATE'. "
            "Otherwise, provide specific feedback for improvement."
        ),
    )

    # Set up a round-robin team with termination condition
    termination = MaxMessageTermination(max_messages=6)
    team = RoundRobinGroupChat(
        participants=[assistant, critic],
        termination_condition=termination,
    )

    print("=== AutoGen Two-Agent Chat ===\n")

    task = "Explain the key differences between LangGraph and AutoGen for building multi-agent systems."
    print(f"Task: {task}\n")

    result = await team.run(task=task)

    print("--- Conversation ---")
    for message in result.messages:
        print(f"[{message.source}] {message.content[:300]}")
        print()

    await model_client.close()


if __name__ == "__main__":
    asyncio.run(main())
