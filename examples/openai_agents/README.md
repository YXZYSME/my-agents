# OpenAI Agents SDK Examples

Working examples using the [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) for building agents with handoff patterns.

## Prerequisites

```bash
uv sync --extra openai
```

Set your API key:
```bash
export OPENAI_API_KEY=sk-...
```

## Examples

### Basic Agent (`basic_agent.py`)
A simple agent with tool calling using the OpenAI Agents SDK.

```bash
python -m examples.openai_agents.basic_agent
```

### Multi-Agent Handoff (`multi_agent_handoff.py`)
Agent-to-agent handoff pattern where a triage agent routes to specialists.

```bash
python -m examples.openai_agents.multi_agent_handoff
```
