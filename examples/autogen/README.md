# AutoGen/AG2 Examples

Working examples using [AutoGen](https://microsoft.github.io/autogen/) (AG2) for event-driven multi-agent systems.

## Prerequisites

```bash
uv sync --extra autogen
```

Set your API key:
```bash
export OPENAI_API_KEY=sk-...
```

## Examples

### Two-Agent Chat (`two_agent_chat.py`)
Basic conversation between two agents — an assistant and a user proxy.

```bash
python -m examples.autogen.two_agent_chat
```

### Group Chat (`group_chat.py`)
Multi-agent group chat with round-robin turn-taking.

```bash
python -m examples.autogen.group_chat
```

### Tool Use Agent (`tool_use_agent.py`)
Agent with function tool calling for web search and calculations.

```bash
python -m examples.autogen.tool_use_agent
```

### Event-Driven (`event_driven.py`)
Core API event-driven pattern with streaming runtime.

```bash
python -m examples.autogen.event_driven
```
