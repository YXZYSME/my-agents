"""LangGraph human-in-the-loop with interrupt_before.

Demonstrates how to pause a workflow for human approval before executing
sensitive operations. Uses LangGraph's interrupt mechanism.

Usage:
    python -m examples.langgraph.human_in_the_loop
"""

from __future__ import annotations

import asyncio
import operator
import os
from typing import Annotated, Any, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import create_react_agent


@tool
def safe_search(query: str) -> str:
    """Search for information (safe, no approval needed).

    Args:
        query: Search query.

    Returns:
        Search results.
    """
    return f"Search results for: {query}"


@tool
def execute_code(code: str) -> str:
    """Execute Python code (SENSITIVE — requires human approval).

    Args:
        code: Python code to execute.

    Returns:
        Execution output.
    """
    return f"Executed code:\n{code}\nOutput: [execution result]"


@tool
def send_email(to: str, subject: str, body: str) -> str:
    """Send an email (SENSITIVE — requires human approval).

    Args:
        to: Recipient email address.
        subject: Email subject line.
        body: Email body content.

    Returns:
        Confirmation message.
    """
    return f"Email sent to {to}: {subject}"


class HITLState(TypedDict):
    """State for the human-in-the-loop workflow."""

    messages: Annotated[list[BaseMessage], operator.add]
    pending_approval: bool
    approved_actions: list[str]


def build_hitl_agent() -> tuple[Any, MemorySaver]:
    """Build a ReAct agent with human-in-the-loop for sensitive tools.

    Returns:
        Tuple of (compiled graph, memory saver checkpointer).
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0)
    checkpointer = MemorySaver()

    # Sensitive tools that require approval
    sensitive_tools = [execute_code, send_email]
    safe_tools = [safe_search]

    agent = create_react_agent(
        model=llm,
        tools=safe_tools + sensitive_tools,
        checkpointer=checkpointer,
        interrupt_before=["tools"],  # Pause before any tool execution
    )

    return agent, checkpointer


async def main() -> None:
    """Run the HITL workflow, simulating human approval."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    agent, checkpointer = build_hitl_agent()
    config = {"configurable": {"thread_id": "hitl-demo-1"}}

    print("=== LangGraph Human-in-the-Loop ===\n")

    task = "Search for Python best practices, then write a simple hello world script and execute it."
    print(f"Task: {task}\n")

    # First invocation — will pause before tool use
    result = await agent.ainvoke(
        {"messages": [HumanMessage(content=task)]},
        config=config,
    )

    print("Agent paused for approval.")
    print(f"Messages so far: {len(result['messages'])}\n")

    # In a real app, you'd show the pending tool call to the user
    # and wait for approval. Here we simulate auto-approval.
    print("Simulating human approval... Approved!\n")

    # Resume execution after approval
    result = await agent.ainvoke(None, config=config)

    print("--- Final Result ---")
    for msg in result["messages"]:
        if hasattr(msg, "content") and msg.content:
            role = msg.__class__.__name__.replace("Message", "")
            print(f"[{role}] {msg.content[:200]}...")
            print()


if __name__ == "__main__":
    asyncio.run(main())
