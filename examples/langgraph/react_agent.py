"""LangGraph ReAct agent with tool calling.

Demonstrates the ReAct (Reasoning + Acting) pattern using LangGraph's
prebuilt `create_react_agent`. The agent can search the web and reason
about the results to answer questions.

Usage:
    python -m examples.langgraph.react_agent
"""

from __future__ import annotations

import asyncio
import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent


@tool
def web_search(query: str) -> str:
    """Search the web for information.

    Args:
        query: The search query string.

    Returns:
        Search results as a formatted string.
    """
    # In production, replace with actual Tavily/Serper API call.
    # This stub demonstrates the tool interface.
    return f"Search results for '{query}': [Example results would appear here from Tavily/Serper API]"


@tool
def calculator(expression: str) -> str:
    """Evaluate a mathematical expression.

    Args:
        expression: A mathematical expression to evaluate.

    Returns:
        The result of the calculation.
    """
    try:
        # Only allow safe math operations
        allowed_chars = set("0123456789+-*/.() ")
        if not all(c in allowed_chars for c in expression):
            return "Error: Invalid characters in expression"
        result = eval(expression)  # noqa: S307 — restricted to numeric chars
        return str(result)
    except Exception as e:
        return f"Error: {e}"


def create_agent() -> object:
    """Create a ReAct agent with tools.

    Returns:
        A compiled LangGraph agent ready for invocation.
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    tools = [web_search, calculator]

    agent = create_react_agent(
        model=llm,
        tools=tools,
    )
    return agent


async def main() -> None:
    """Run the ReAct agent with a sample query."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    agent = create_agent()

    print("=== LangGraph ReAct Agent ===\n")

    query = "What is the population of Tokyo? Calculate what percentage of Japan's population lives there."
    print(f"Query: {query}\n")

    result = await agent.ainvoke(
        {"messages": [HumanMessage(content=query)]},
    )

    # Print the final response
    for message in result["messages"]:
        if hasattr(message, "content") and message.content:
            role = message.__class__.__name__.replace("Message", "")
            print(f"[{role}] {message.content}\n")


if __name__ == "__main__":
    asyncio.run(main())
