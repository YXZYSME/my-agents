"""CrewAI role-based crew for content creation.

Demonstrates CrewAI's role-based agent paradigm where agents have
distinct roles, goals, and backstories. The crew collaborates
to produce a final deliverable.

Usage:
    python -m examples.crewai.role_based_crew
"""

from __future__ import annotations

import os

from crewai import Agent, Crew, Process, Task
from dotenv import load_dotenv


def create_crew() -> Crew:
    """Create a content creation crew with three specialized agents.

    Returns:
        A configured Crew ready to kick off.
    """
    # Researcher agent — gathers information
    researcher = Agent(
        role="Senior Research Analyst",
        goal="Gather comprehensive, accurate information on the given topic",
        backstory=(
            "You are an experienced research analyst with a keen eye for detail. "
            "You excel at finding reliable sources and synthesizing complex "
            "information into clear, structured findings."
        ),
        verbose=True,
        allow_delegation=False,
    )

    # Writer agent — creates content
    writer = Agent(
        role="Technical Content Writer",
        goal="Transform research findings into engaging, well-structured technical content",
        backstory=(
            "You are a skilled technical writer who can explain complex topics "
            "in an accessible way. You write clear prose with good structure, "
            "using headers, bullet points, and code examples where appropriate."
        ),
        verbose=True,
        allow_delegation=False,
    )

    # Editor agent — reviews and polishes
    editor = Agent(
        role="Senior Editor",
        goal="Review and polish content for accuracy, clarity, and style",
        backstory=(
            "You are a meticulous editor with years of experience in technical "
            "publishing. You catch errors, improve clarity, and ensure consistency. "
            "You provide constructive feedback and final approval."
        ),
        verbose=True,
        allow_delegation=False,
    )

    # Define tasks
    research_task = Task(
        description=(
            "Research the current state of AI agent frameworks in 2026. "
            "Cover LangGraph, AutoGen, CrewAI, and OpenAI Agents SDK. "
            "Focus on: architecture differences, key features, use cases, "
            "and community adoption. Provide structured findings."
        ),
        expected_output="A structured research document with findings on each framework",
        agent=researcher,
    )

    writing_task = Task(
        description=(
            "Using the research findings, write a comprehensive comparison "
            "article about AI agent frameworks. Include an introduction, "
            "framework-by-framework analysis, comparison table, and conclusion "
            "with recommendations for different use cases."
        ),
        expected_output="A well-structured technical article (800-1200 words)",
        agent=writer,
    )

    editing_task = Task(
        description=(
            "Review the written article for technical accuracy, clarity, "
            "grammar, and style. Ensure all claims are supported by the "
            "research. Polish the content for publication."
        ),
        expected_output="Final polished article ready for publication",
        agent=editor,
    )

    crew = Crew(
        agents=[researcher, writer, editor],
        tasks=[research_task, writing_task, editing_task],
        process=Process.sequential,
        verbose=True,
    )

    return crew


def main() -> None:
    """Run the content creation crew."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    print("=== CrewAI Role-Based Crew ===\n")

    crew = create_crew()
    result = crew.kickoff()

    print("\n--- Final Output ---")
    print(result)


if __name__ == "__main__":
    main()
