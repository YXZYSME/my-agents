"""OpenAI Agents SDK — multi-agent handoff pattern.

Demonstrates agent-to-agent handoffs where a triage agent routes
conversations to specialized agents based on the request type.

Usage:
    python -m examples.openai_agents.multi_agent_handoff
"""

from __future__ import annotations

import asyncio
import os

from agents import Agent, Runner, function_tool
from dotenv import load_dotenv


@function_tool
def search_docs(query: str) -> str:
    """Search technical documentation.

    Args:
        query: Documentation search query.

    Returns:
        Relevant documentation excerpts.
    """
    return f"Documentation for '{query}': [Relevant docs would be returned here from your knowledge base]"


@function_tool
def check_order_status(order_id: str) -> str:
    """Check the status of a customer order.

    Args:
        order_id: The order identifier.

    Returns:
        Order status information.
    """
    return f"Order {order_id}: Shipped on 2026-03-15, expected delivery 2026-03-19, carrier: FedEx"


@function_tool
def create_support_ticket(title: str, description: str) -> str:
    """Create a support ticket.

    Args:
        title: Ticket title.
        description: Detailed description of the issue.

    Returns:
        Ticket confirmation.
    """
    return f"Ticket created: #{hash(title) % 10000:04d} — '{title}'"


def build_agents() -> Agent:
    """Build the multi-agent system with handoffs.

    Returns:
        The triage agent (entry point) with handoff targets configured.
    """
    # Technical support agent
    tech_support = Agent(
        name="tech_support",
        instructions=(
            "You are a technical support specialist. Help users with "
            "technical issues, search documentation, and provide solutions. "
            "Be patient and thorough in your explanations."
        ),
        tools=[search_docs, create_support_ticket],
        model="gpt-4o",
    )

    # Order support agent
    order_support = Agent(
        name="order_support",
        instructions=(
            "You are an order support specialist. Help users track orders, "
            "handle returns, and resolve shipping issues. Be empathetic "
            "and solution-oriented."
        ),
        tools=[check_order_status, create_support_ticket],
        model="gpt-4o",
    )

    # Triage agent — routes to specialists
    triage = Agent(
        name="triage",
        instructions=(
            "You are a customer support triage agent. Greet the customer, "
            "understand their issue, and hand off to the appropriate specialist:\n"
            "- For technical issues, bugs, or documentation questions → tech_support\n"
            "- For order tracking, shipping, or returns → order_support\n"
            "If unclear, ask a clarifying question before routing."
        ),
        handoffs=[tech_support, order_support],
        model="gpt-4o",
    )

    return triage


async def main() -> None:
    """Run the multi-agent handoff system."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    triage_agent = build_agents()

    print("=== OpenAI Agents SDK — Multi-Agent Handoff ===\n")

    # Scenario 1: Technical issue
    queries = [
        "I'm getting a 'ModuleNotFoundError' when trying to import langgraph. Can you help?",
        "Where is my order #12345? It was supposed to arrive yesterday.",
    ]

    for query in queries:
        print(f"Customer: {query}\n")
        result = await Runner.run(triage_agent, query)
        print(f"Agent: {result.final_output}\n")
        print("---\n")


if __name__ == "__main__":
    asyncio.run(main())
