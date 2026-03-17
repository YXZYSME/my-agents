"""LangGraph stateful workflow with checkpointing.

Demonstrates persistent state management using MemorySaver. The workflow
maintains state across invocations, allowing pause/resume and conversation
continuity.

Usage:
    python -m examples.langgraph.stateful_workflow
"""

from __future__ import annotations

import asyncio
import os
from typing import Any, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph


class ConversationState(TypedDict):
    """Persistent conversation state."""

    messages: list[dict[str, str]]
    context: dict[str, Any]
    turn_count: int
    summary: str


def create_chat_node(llm: ChatOpenAI) -> Any:
    """Create a chat node that maintains conversation history.

    Args:
        llm: The language model to use.

    Returns:
        Async callable graph node.
    """

    async def chat(state: ConversationState) -> dict[str, Any]:
        # Build prompt with conversation history
        history = "\n".join(
            f"{m['role']}: {m['content']}" for m in state["messages"][-10:]
        )
        prompt = f"Conversation so far:\n{history}\n\nRespond helpfully to the latest message."

        response = await llm.ainvoke([HumanMessage(content=prompt)])

        new_messages = state["messages"] + [
            {"role": "assistant", "content": response.content}
        ]

        return {
            "messages": new_messages,
            "turn_count": state["turn_count"] + 1,
            "context": state["context"],
            "summary": state["summary"],
        }

    return chat


def create_summarize_node(llm: ChatOpenAI) -> Any:
    """Create a node that summarizes long conversations.

    Args:
        llm: The language model to use.

    Returns:
        Async callable graph node.
    """

    async def summarize(state: ConversationState) -> dict[str, Any]:
        if len(state["messages"]) < 6:
            return state

        history = "\n".join(
            f"{m['role']}: {m['content']}" for m in state["messages"]
        )
        prompt = f"Summarize this conversation concisely:\n{history}"
        response = await llm.ainvoke([HumanMessage(content=prompt)])

        return {
            **state,
            "summary": response.content,
            # Keep only recent messages after summarizing
            "messages": state["messages"][-4:],
        }

    return summarize


def should_summarize(state: ConversationState) -> str:
    """Decide whether to summarize the conversation.

    Args:
        state: Current conversation state.

    Returns:
        Next node name: "summarize" or END.
    """
    if state["turn_count"] > 0 and state["turn_count"] % 5 == 0:
        return "summarize"
    return END


def build_stateful_workflow() -> tuple[Any, MemorySaver]:
    """Build a stateful conversation workflow with checkpointing.

    Returns:
        Tuple of (compiled graph, checkpointer).
    """
    llm = ChatOpenAI(model="gpt-4o", temperature=0.7)
    checkpointer = MemorySaver()

    graph = StateGraph(ConversationState)

    graph.add_node("chat", create_chat_node(llm))
    graph.add_node("summarize", create_summarize_node(llm))

    graph.set_entry_point("chat")
    graph.add_conditional_edges("chat", should_summarize)
    graph.add_edge("summarize", END)

    return graph.compile(checkpointer=checkpointer), checkpointer


async def main() -> None:
    """Run the stateful workflow demonstrating persistence."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    workflow, checkpointer = build_stateful_workflow()
    thread_id = "stateful-demo-1"
    config = {"configurable": {"thread_id": thread_id}}

    print("=== LangGraph Stateful Workflow ===\n")

    # Simulate a multi-turn conversation
    queries = [
        "Hello! I'm building an AI agent system. What frameworks should I consider?",
        "Tell me more about LangGraph specifically.",
        "How does it compare to AutoGen for multi-agent systems?",
    ]

    for i, query in enumerate(queries, 1):
        print(f"--- Turn {i} ---")
        print(f"User: {query}\n")

        result = await workflow.ainvoke(
            {
                "messages": [{"role": "user", "content": query}],
                "context": {},
                "turn_count": i - 1,
                "summary": "",
            },
            config=config,
        )

        last_msg = result["messages"][-1]
        print(f"Assistant: {last_msg['content'][:300]}...")
        print(f"(Turn count: {result['turn_count']}, Messages: {len(result['messages'])})\n")


if __name__ == "__main__":
    asyncio.run(main())
