# LangGraph Examples

Working examples using [LangGraph](https://langchain-ai.github.io/langgraph/) for graph-based agent workflows.

## Prerequisites

```bash
uv sync --extra langgraph
```

Set your API key:
```bash
export OPENAI_API_KEY=sk-...
```

## Examples

### ReAct Agent (`react_agent.py`)
A reasoning-and-acting agent using LangGraph's `create_react_agent` prebuilt. Demonstrates tool calling with a web search tool.

```bash
python -m examples.langgraph.react_agent
```

### Multi-Agent Supervisor (`multi_agent_supervisor.py`)
Supervisor pattern where a manager agent routes tasks to specialized worker agents (researcher, coder).

```bash
python -m examples.langgraph.multi_agent_supervisor
```

### Human-in-the-Loop (`human_in_the_loop.py`)
Demonstrates `interrupt_before` for requiring human approval before sensitive tool execution.

```bash
python -m examples.langgraph.human_in_the_loop
```

### Stateful Workflow (`stateful_workflow.py`)
Checkpointed workflow using `MemorySaver` for persistence across invocations.

```bash
python -m examples.langgraph.stateful_workflow
```
