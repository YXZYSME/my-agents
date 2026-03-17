"""CrewAI sequential process — step-by-step task execution.

Demonstrates CrewAI's sequential process where tasks are executed
in order, with each task's output feeding into the next.

Usage:
    python -m examples.crewai.sequential_process
"""

from __future__ import annotations

import os

from crewai import Agent, Crew, Process, Task
from dotenv import load_dotenv


def create_code_review_crew() -> Crew:
    """Create a code review crew with sequential process.

    Returns:
        A configured Crew with sequential task execution.
    """
    # Analyzer — understands the code
    analyzer = Agent(
        role="Code Analyzer",
        goal="Thoroughly analyze code structure, patterns, and potential issues",
        backstory=(
            "You are an expert code analyzer who can quickly understand "
            "codebases and identify patterns, anti-patterns, and areas "
            "for improvement."
        ),
        verbose=True,
        allow_delegation=False,
    )

    # Security reviewer — checks for vulnerabilities
    security_reviewer = Agent(
        role="Security Reviewer",
        goal="Identify security vulnerabilities and recommend fixes",
        backstory=(
            "You are a security specialist focused on application security. "
            "You know OWASP Top 10, common Python vulnerabilities, and "
            "security best practices for AI applications."
        ),
        verbose=True,
        allow_delegation=False,
    )

    # Report generator — produces the final review
    reporter = Agent(
        role="Review Report Generator",
        goal="Compile findings into a clear, actionable code review report",
        backstory=(
            "You are a technical writer who specializes in creating clear, "
            "well-organized code review reports. You prioritize findings "
            "by severity and provide actionable recommendations."
        ),
        verbose=True,
        allow_delegation=False,
    )

    # Sample code to review
    sample_code = '''
def process_user_input(data):
    query = f"SELECT * FROM users WHERE name = '{data['name']}'"
    result = db.execute(query)
    password = data.get("password", "admin123")
    token = hashlib.md5(password.encode()).hexdigest()
    return {"user": result, "token": token}
'''

    # Sequential tasks
    analysis_task = Task(
        description=f"Analyze this Python code for quality and patterns:\n```python\n{sample_code}\n```\nIdentify code smells, type hint issues, and architectural concerns.",
        expected_output="Detailed code analysis with identified issues",
        agent=analyzer,
    )

    security_task = Task(
        description="Review the code analysis findings and the original code for security vulnerabilities. Check for SQL injection, weak crypto, hardcoded secrets, and other OWASP issues.",
        expected_output="Security findings with severity ratings (Critical/High/Medium/Low)",
        agent=security_reviewer,
    )

    report_task = Task(
        description="Compile the code analysis and security review into a final report. Organize by severity, provide fix recommendations, and include a summary score.",
        expected_output="Complete code review report with prioritized findings and fixes",
        agent=reporter,
    )

    return Crew(
        agents=[analyzer, security_reviewer, reporter],
        tasks=[analysis_task, security_task, report_task],
        process=Process.sequential,
        verbose=True,
    )


def main() -> None:
    """Run the sequential code review process."""
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY in .env to run this example")
        return

    print("=== CrewAI Sequential Process ===\n")

    crew = create_code_review_crew()
    result = crew.kickoff()

    print("\n--- Code Review Report ---")
    print(result)


if __name__ == "__main__":
    main()
