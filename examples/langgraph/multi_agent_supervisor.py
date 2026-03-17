"""LangGraph multi-agent supervisor pattern.

Demonstrates a supervisor agent that routes tasks to specialized worker
agents. The supervisor decides which worker should handle each sub-task
and synthesizes the final response.

Usage:
    python -m examples.langgraph.multi_agent_supervisor
"""

from __future__ import annotations

import asyncio
import operator
import os
from typing import Annotated, Any, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph


class AgentState(TypedDict):
    """State shared across the supervisor workflow."""

    messages: Annotated[list[BaseMessage], operator.add]
    next_agent: str
    final_answer: str


def create_researcher_node(llm: ChatOpenAI) -> Any:
    """Create a researcher agent node.

    Args:
        llm: The language model to use.

    Returns:
        A callable node function for the graph.
    """
    system = SystemMessage(
        content="You are a research specialist. Gather information and provide "
        "detailed findings. Be thorough and cite your reasoning."
    )

    async def researcher(state: AgentState) -> dict[str, Any]:
        messages = [system, *state["messages"]]
        response = await llm.ainvoke(messages)
        return {"messages": [response], "next_agent": "supervisor"}

    return researcher


def create_coder_node(llm: ChatOpenAI) -> Any:
    """Create a coder agent node.

    Args:
        llm: The language model to use.

    Returns:
        A callable node function for the graph.
    """
    system = SystemMessage(
        content="You are a coding specialist. Write clean, typed Python code "
        "with proper error handling. Include docstrings and type hints."
    )

    async def coder(state: AgentState) -> dict[str, Any]:
        messages = [system, *state["messages"]]
        response = await llm.ainvoke(messages)
        return {"messages": [response], "next_agent": "supervisor"}

    return coder


def create_supervisor_node(llm: ChatOpenAI) -> Any:
    """Create the supervisor agent node that routes tasks.

    Args:
        llm: The language model to use.

    Returns:
        A callable node function for the graph.
    """
    system = SystemMessage(
        content="You are a team supervisor managing a researcher and a coder. "
        "Analyze the task and decide which worker should handle it next. "
        "Respond with EXACTLY one of: 'researcher', 'coder', or 'FINISH'. "
        "Say 'FINISH' only when the task is fully complete."
    )

    async def supervisor(state: AgentState) -> dict[str, Any]:
        messages = [system, *state["messages"]]
        response = await llm.ainvoke(messages)
        content = response.content.strip().lower()

        if "finish" in content:
            next_agent = "FINISH"
        elif "researcher" in content:
            next_agent = "researcher"
        elif "coder" in content:
            next_agent = "coder"
        else:
            next_agent = "FINISH"

        return {
            "messages": [response],
            "next_agent": next_agent,
            "final_answer": response.content if next_agent == "FINISH" else "",
        }

    return supervisor


def route_supervisor(state: AgentState) -> str:
    """Route from supervisor to the next node.

    Args:
        state: Current workflow state.

    Returns:
        Name of the next node or END.
    """
    next_agent = state.get("next_agent", "FINISH")
    if next_agent == "FINISH":
        return END
    return next_agent


def build_supervisor_graph() -> Any:
    """Build the supervisor workflow graph.

    Returns:
        Compiled StateGraph ready for invocation.
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0)

    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("supervisor", create_supervisor_node(llm))
    graph.add_node("researcher", create_researcher_node(llm))
    graph.add_node("coder", create_coder_node(llm))

    # Set entry point
    graph.set_entry_point("supervisor")

    # Add edges
    graph.add_conditional_edges("supervisor", route_supervisor)
    graph.add_edge("researcher", "supervisor")
    graph.add_edge("coder", "supervisor")

    return graph.compile()


async def main() -> None:
    """Run the supervisor workflow with a sample task."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    workflow = build_supervisor_graph()

    print("=== LangGraph Multi-Agent Supervisor ===\n")

    task = (
        "Research the best practices for building REST APIs in Python, "
        "then write a simple FastAPI endpoint that follows those practices."
    )
    print(f"Task: {task}\n")

    result = await workflow.ainvoke(
        {
            "messages": [HumanMessage(content=task)],
            "next_agent": "",
            "final_answer": "",
        }
    )

    print("--- Final Result ---")
    if result.get("final_answer"):
        print(result["final_answer"])
    else:
        last_msg = result["messages"][-1]
        print(last_msg.content)


if __name__ == "__main__":
    asyncio.run(main())
