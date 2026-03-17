# Architecture

This document describes the system architecture of the Agentic Monorepo Template, including component relationships, data flow, and the design principles behind each layer.

## Design Principles

The monorepo is organized around four core principles:

1. **Framework agnosticism** -- Base classes define contracts that work across LangGraph, AutoGen/AG2, CrewAI, and OpenAI Agents SDK. You write agents and tools once and plug them into any framework.
2. **Composability** -- Agents, tools, workflows, and memory are independent modules that compose freely. A workflow can mix agents from different domains; an agent can use any combination of tools.
3. **Safety by default** -- Guardrails (input validation, output filtering, budget limiting) are first-class components, not afterthoughts.
4. **Observable operations** -- Every layer emits structured logs, traces, and metrics so you can debug and monitor production workloads.

## High-Level Architecture

```mermaid
graph TB
    subgraph Agents["Agents"]
        R[Researcher]
        C[Coder]
        V[Reviewer]
        Custom["Your Agent"]
    end

    subgraph Workflows["Workflows"]
        SEQ[Sequential]
        PAR[Parallel]
        SUP[Supervisor]
        SWM[Swarm]
    end

    subgraph Tools["Tools"]
        WS[Web Search]
        CE[Code Executor]
        FM[File Manager]
        MCP[MCP Client]
    end

    subgraph Memory["Memory"]
        ST[Short-Term]
        LT[Long-Term / Vector DB]
        SS[Shared State]
    end

    subgraph Support["Support"]
        OBS[Observability]
        GR[Guardrails]
        EV[Evals]
    end

    Agents --> Workflows
    Workflows --> Tools
    Workflows --> Memory
    Tools --> Support
    Memory --> Support
    OBS -.->|traces| Agents
    GR -.->|validates| Workflows
    EV -.->|benchmarks| Agents
```

## Repository Structure

```
agentic-monorepo-template/
├── agents/              # Agent definitions with personas and prompts
│   ├── base.py          # BaseAgent abstract class
│   ├── researcher/      # Research agent (web search, analysis)
│   ├── coder/           # Code generation agent
│   └── reviewer/        # Code review agent
├── workflows/           # Orchestration patterns
│   ├── base.py          # BaseWorkflow abstract class
│   ├── sequential.py    # Linear pipeline
│   ├── parallel.py      # Fan-out/fan-in
│   ├── supervisor.py    # Manager/worker delegation
│   └── swarm.py         # Peer-to-peer handoffs
├── tools/               # External tool integrations
│   ├── base.py          # BaseTool abstract class
│   ├── web_search.py    # Tavily / Serper search
│   ├── code_executor.py # Sandboxed Python execution
│   ├── file_manager.py  # File read/write/search
│   └── mcp_client.py    # Model Context Protocol client
├── memory/              # State and memory management
│   ├── base.py          # BaseMemory abstract class
│   ├── short_term.py    # In-process LRU buffer
│   ├── long_term.py     # ChromaDB vector store
│   └── shared_state.py  # Cross-agent key-value store
├── skills/              # Reusable skill modules (SKILL.md standard)
├── examples/            # Framework-specific working examples
│   ├── langgraph/       # ReAct agent, supervisor, HITL, stateful
│   ├── autogen/         # Two-agent chat, group chat, tool use, events
│   ├── crewai/          # Role-based crews, sequential process
│   └── openai_agents/   # Basic agent, multi-agent handoff
├── guardrails/          # Safety and validation
│   ├── input_validator.py
│   ├── output_validator.py
│   └── budget_limiter.py
├── observability/       # Tracing, logging, metrics
│   ├── tracer.py        # OpenTelemetry-compatible tracing
│   ├── logger.py        # structlog configuration
│   └── metrics.py       # Custom metrics collector
├── evals/               # Evaluation and benchmarking
├── config/              # Configuration management
│   ├── models.yaml      # LLM model presets
│   └── environments/    # Per-environment settings
├── tests/               # Unit, integration, e2e tests
└── scripts/             # Dev tooling and scaffolding
```

## Component Deep Dives

### Agents Layer

Every agent extends `BaseAgent` (defined in `agents/base.py`). The base class provides:

| Feature | Description |
|---|---|
| `AgentConfig` | Pydantic model holding name, model, temperature, max tokens, system prompt, and tool list |
| `AgentMessage` | Pydantic model for conversation messages with role, content, and metadata |
| `setup()` / `teardown()` | Async lifecycle hooks for resource initialization and cleanup |
| `run(input_data)` | Abstract method -- the agent's core logic |
| Context manager support | `async with agent:` calls setup/teardown automatically |
| Conversation history | Built-in message buffer via `add_message()` and `clear_history()` |

```mermaid
classDiagram
    class BaseAgent {
        +AgentConfig config
        +list~AgentMessage~ conversation_history
        +setup() async
        +teardown() async
        +run(input_data) async AgentMessage
        +add_message(role, content)
        +clear_history()
    }

    class ResearcherAgent {
        +int search_depth
        +run(input_data) async AgentMessage
    }

    class CoderAgent {
        +str language
        +run(input_data) async AgentMessage
    }

    class ReviewerAgent {
        +run(input_data) async AgentMessage
    }

    BaseAgent <|-- ResearcherAgent
    BaseAgent <|-- CoderAgent
    BaseAgent <|-- ReviewerAgent
```

Each agent lives in its own directory with three files:

- **`agent.py`** -- The `BaseAgent` subclass implementing `run()`.
- **`prompts.py`** -- System prompt constants and prompt templates.
- **`config.yaml`** -- Default configuration (model, temperature, tools, custom settings).

### Tools Layer

Tools extend `BaseTool` (defined in `tools/base.py`). Each tool exposes:

| Property/Method | Description |
|---|---|
| `name` | Unique string identifier (e.g., `"web_search"`) |
| `description` | Natural-language description the LLM uses to decide when to invoke the tool |
| `parameters` | JSON Schema describing accepted arguments |
| `execute(**kwargs)` | Async method that performs the action and returns a `ToolResult` |
| `to_openai_schema()` | Converts the tool to OpenAI function-calling format |
| `to_langchain_schema()` | Converts the tool to LangChain tool format |

The adapter methods (`to_openai_schema`, `to_langchain_schema`) are what make tools framework-agnostic. You write a tool once, and it plugs into any supported framework.

```mermaid
classDiagram
    class BaseTool {
        +name: str
        +description: str
        +parameters: dict
        +execute(**kwargs) async ToolResult
        +to_openai_schema() dict
        +to_langchain_schema() dict
    }

    class ToolResult {
        +bool success
        +Any output
        +str|None error
        +dict metadata
    }

    BaseTool ..> ToolResult : returns

    class WebSearchTool
    class CodeExecutorTool
    class FileManagerTool
    class MCPToolAdapter

    BaseTool <|-- WebSearchTool
    BaseTool <|-- CodeExecutorTool
    BaseTool <|-- FileManagerTool
    BaseTool <|-- MCPToolAdapter
```

**MCP Integration**: The `MCPClient` class connects to Model Context Protocol servers to discover and invoke remote tools. `MCPToolAdapter` wraps an MCP-discovered tool as a `BaseTool`, making remote tools interchangeable with local ones.

### Workflows Layer

Workflows extend `BaseWorkflow` (defined in `workflows/base.py`). A workflow takes a list of agents and orchestrates their execution according to a specific pattern.

```mermaid
graph LR
    subgraph Sequential
        A1[Agent 1] --> A2[Agent 2] --> A3[Agent 3]
    end

    subgraph Parallel
        B1[Agent A] --> AGG[Aggregator]
        B2[Agent B] --> AGG
        B3[Agent C] --> AGG
    end

    subgraph Supervisor
        S[Supervisor] --> W1[Worker 1]
        S --> W2[Worker 2]
        W1 --> S
        W2 --> S
    end

    subgraph Swarm
        P1[Agent X] -->|HANDOFF| P2[Agent Y]
        P2 -->|HANDOFF| P3[Agent Z]
        P3 -->|DONE| Result
    end
```

| Workflow | Class | Use Case |
|---|---|---|
| Sequential | `SequentialWorkflow` | Linear pipelines where each agent refines the previous output (research then code then review) |
| Parallel | `ParallelWorkflow` | Independent tasks that can run concurrently, with results aggregated (multi-source research) |
| Supervisor | `SupervisorWorkflow` | A manager agent delegates subtasks to specialist workers in a loop |
| Swarm | `SwarmWorkflow` | Peer-to-peer collaboration where agents hand off to each other via `HANDOFF:` signals |

All workflows track execution with `WorkflowStep` objects and return a `WorkflowResult` containing success status, the full step trace, and the final output.

### Memory Layer

Memory modules extend `BaseMemory` (defined in `memory/base.py`), providing a unified async interface:

| Method | Description |
|---|---|
| `get(key)` | Retrieve a value by key |
| `set(key, value, **metadata)` | Store a value with optional metadata |
| `delete(key)` | Remove a key |
| `search(query, top_k)` | Find entries by similarity or substring |
| `clear()` | Remove all entries |

Three implementations serve different scopes:

| Implementation | Backend | Scope | Best For |
|---|---|---|---|
| `ShortTermMemory` | In-process `OrderedDict` with LRU eviction | Single session | Conversation context within a workflow run |
| `LongTermMemory` | ChromaDB vector store (falls back to dict) | Persistent across sessions | Semantic search over accumulated knowledge |
| `SharedState` | Thread-safe dict with `asyncio.Lock` | Cross-agent within a process | Coordinating state between agents in a workflow |

`SharedState` also supports a pub/sub pattern: agents can `subscribe(key, callback)` to be notified when another agent updates a value.

### Guardrails Layer

Three guardrail components protect the system:

1. **`InputValidator`** -- Checks incoming text for prompt-injection patterns, excessive length, and null bytes. Rejects or sanitizes before the input reaches any agent.
2. **`OutputValidator`** -- Scans agent output for leaked API keys, hardcoded secrets, PII (SSNs, credit card numbers, emails), and redacts them automatically.
3. **`BudgetLimiter`** -- Tracks cumulative token usage and estimated cost per model. Raises `BudgetExceededError` when limits are hit, preventing runaway costs.

### Observability Layer

| Component | Purpose | Technology |
|---|---|---|
| `Tracer` | Distributed tracing with span hierarchy | OpenTelemetry (optional OTLP export) |
| `get_logger` / `configure_logging` | Structured JSON or console logging | `structlog` |
| `MetricsCollector` | Counters, gauges, and histograms for agent metrics | Custom (exportable to Prometheus/Datadog) |

### Configuration Layer

Configuration follows a layered approach:

1. **`config/models.yaml`** -- Defines LLM model presets (provider, model ID, max tokens, temperature) and default model assignments by task type.
2. **`config/environments/`** -- Per-environment YAML files (`development.yaml`, `staging.yaml`, `production.yaml`) controlling log levels, budgets, infrastructure URLs, and guardrail settings.
3. **Agent `config.yaml`** -- Each agent directory contains its own config specifying model, tools, and custom settings.
4. **`.env`** -- API keys and secrets loaded via `python-dotenv`.

Environment-specific configs use `${VAR}` placeholder syntax for secrets that should come from environment variables in production.

## Data Flow

The following diagram shows how data flows through the system during a typical workflow execution:

```mermaid
sequenceDiagram
    participant User
    participant Guardrails
    participant Workflow
    participant Agent
    participant Tool
    participant Memory
    participant Observability

    User->>Guardrails: Raw input
    Guardrails->>Guardrails: InputValidator.validate()
    Guardrails->>Workflow: Sanitized input

    Workflow->>Observability: Start trace span
    Workflow->>Agent: Dispatch task

    Agent->>Memory: Load context (ShortTermMemory.get)
    Agent->>Tool: Execute tool (e.g., web_search)
    Tool-->>Agent: ToolResult
    Agent->>Memory: Store results (SharedState.set)
    Agent-->>Workflow: AgentMessage

    Workflow->>Guardrails: Agent output
    Guardrails->>Guardrails: OutputValidator.validate()
    Guardrails->>Guardrails: BudgetLimiter.record_usage()

    Workflow->>Observability: End trace span
    Workflow-->>User: WorkflowResult
```

## Framework Adapter Pattern

The monorepo does not lock you into one agentic framework. Instead, the base classes define framework-neutral contracts:

- `BaseAgent.run()` accepts a string or dict and returns an `AgentMessage`.
- `BaseTool.execute()` accepts keyword arguments and returns a `ToolResult`.
- `BaseTool.to_openai_schema()` and `to_langchain_schema()` produce framework-specific descriptors.

The `examples/` directory demonstrates how these base abstractions map onto each framework:

| Framework | Agent Mapping | Tool Mapping | State Mapping |
|---|---|---|---|
| **LangGraph** | `create_react_agent` node | `@tool` decorator or `bind_tools` | `StateGraph` checkpoints |
| **AutoGen/AG2** | `AssistantAgent` | `FunctionTool` | Message-based history |
| **CrewAI** | `Agent` with role/goal/backstory | `@tool` decorator | Shared crew memory |
| **OpenAI Agents SDK** | `Agent` with instructions | `function_tool` | Context variables |

This means you can develop and test agents using the base classes, then deploy them through whichever framework best fits your production requirements.

## Skills System

Skills are self-contained capability modules that follow the SKILL.md standard. Each skill directory contains:

- **`SKILL.md`** -- YAML frontmatter declaring name, description, version, triggers, inputs, and outputs, followed by Markdown instructions.
- **`scripts/`** -- Implementation code.
- **`references/`** -- Supporting documentation and templates.

Skills differ from tools in scope: a tool is a single function (e.g., "search the web"), while a skill is a higher-level capability that may combine multiple tools and include its own documentation and patterns. Agents discover and load skills based on trigger phrases in the SKILL.md frontmatter.

## Infrastructure Dependencies

The development environment uses three containerized services (managed via `docker-compose.yml`):

| Service | Image | Port | Purpose |
|---|---|---|---|
| Redis | `redis:7-alpine` | 6379 | Caching, pub/sub, session storage |
| PostgreSQL | `postgres:16-alpine` | 5432 | Persistent storage, evaluation results |
| ChromaDB | `chromadb/chroma:latest` | 8000 | Vector database for long-term memory |

All three are optional for basic development. The codebase includes graceful fallbacks (e.g., `LongTermMemory` falls back to an in-memory dict when ChromaDB is unavailable).
