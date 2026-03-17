"""AutoGen agent with tool calling.

Demonstrates function tool registration and invocation with AutoGen's
AssistantAgent. Tools are defined as regular Python functions.

Usage:
    python -m examples.autogen.tool_use_agent
"""

from __future__ import annotations

import asyncio
import os

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import MaxMessageTermination
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_core.tools import FunctionTool
from autogen_ext.models.openai import OpenAIChatCompletionClient
from dotenv import load_dotenv


def web_search(query: str) -> str:
    """Search the web for information.

    Args:
        query: The search query.

    Returns:
        Search results as text.
    """
    # Stub — replace with actual API call in production
    return f"Search results for '{query}': LangGraph is a graph-based framework for building stateful multi-agent applications. AutoGen uses an event-driven architecture."


def calculate(expression: str) -> str:
    """Perform a mathematical calculation.

    Args:
        expression: A math expression to evaluate.

    Returns:
        The calculation result.
    """
    try:
        allowed = set("0123456789+-*/.() ")
        if not all(c in allowed for c in expression):
            return "Error: Only numeric expressions allowed"
        return str(eval(expression))  # noqa: S307
    except Exception as e:
        return f"Error: {e}"


def get_weather(city: str) -> str:
    """Get the current weather for a city.

    Args:
        city: City name.

    Returns:
        Weather information.
    """
    # Stub — replace with actual weather API
    return f"Weather in {city}: 72°F (22°C), partly cloudy, humidity 45%"


async def main() -> None:
    """Run an agent with tool calling capabilities."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    model_client = OpenAIChatCompletionClient(model="gpt-4o")

    # Wrap functions as FunctionTools
    search_tool = FunctionTool(web_search, description="Search the web for information")
    calc_tool = FunctionTool(calculate, description="Perform mathematical calculations")
    weather_tool = FunctionTool(get_weather, description="Get current weather for a city")

    # Create agent with tools
    agent = AssistantAgent(
        name="tool_agent",
        model_client=model_client,
        tools=[search_tool, calc_tool, weather_tool],
        system_message=(
            "You are a helpful assistant with access to web search, calculator, "
            "and weather tools. Use them to answer questions accurately. "
            "After answering, say 'TERMINATE'."
        ),
    )

    # Single-agent team for tool use
    termination = MaxMessageTermination(max_messages=10)
    team = RoundRobinGroupChat(
        participants=[agent],
        termination_condition=termination,
    )

    print("=== AutoGen Tool Use Agent ===\n")

    task = "What's the weather in San Francisco? Also, what is 15% of 89.99?"
    print(f"Task: {task}\n")

    result = await team.run(task=task)

    print("--- Result ---")
    for message in result.messages:
        print(f"[{message.source}] {message.content[:300]}")
        print()

    await model_client.close()


if __name__ == "__main__":
    asyncio.run(main())
