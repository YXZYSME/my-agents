"""OpenAI Agents SDK — basic agent with tools.

Demonstrates a simple agent using the OpenAI Agents SDK with
function tools and the Runner for execution.

Usage:
    python -m examples.openai_agents.basic_agent
"""

from __future__ import annotations

import asyncio
import os

from agents import Agent, Runner, function_tool
from dotenv import load_dotenv


@function_tool
def search_web(query: str) -> str:
    """Search the web for information.

    Args:
        query: The search query.

    Returns:
        Search results as text.
    """
    # Stub — replace with actual API in production
    return f"Results for '{query}': AI agents are autonomous systems that can reason, plan, and use tools to accomplish tasks."


@function_tool
def get_current_time() -> str:
    """Get the current date and time.

    Returns:
        Current timestamp as a string.
    """
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()


@function_tool
def calculate(expression: str) -> str:
    """Evaluate a mathematical expression.

    Args:
        expression: Math expression to evaluate.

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


async def main() -> None:
    """Run a basic agent with tools."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    agent = Agent(
        name="assistant",
        instructions=(
            "You are a helpful assistant with access to web search, "
            "time, and calculator tools. Answer questions thoroughly "
            "and use your tools when needed."
        ),
        tools=[search_web, get_current_time, calculate],
        model="gpt-4o",
    )

    print("=== OpenAI Agents SDK — Basic Agent ===\n")

    query = "What are AI agents? Also, what is 42 * 17?"
    print(f"Query: {query}\n")

    result = await Runner.run(agent, query)

    print("--- Result ---")
    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
