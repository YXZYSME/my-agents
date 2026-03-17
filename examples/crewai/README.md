# CrewAI Examples

Working examples using [CrewAI](https://docs.crewai.com/) for role-based agent crews.

## Prerequisites

```bash
uv sync --extra crewai
```

Set your API key:
```bash
export OPENAI_API_KEY=sk-...
```

## Examples

### Role-Based Crew (`role_based_crew.py`)
A crew with researcher, writer, and editor agents collaborating on content creation.

```bash
python -m examples.crewai.role_based_crew
```

### Sequential Process (`sequential_process.py`)
Sequential task execution where each agent completes their task before the next begins.

```bash
python -m examples.crewai.sequential_process
```
