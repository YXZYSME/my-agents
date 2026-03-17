# Agentic Monorepo Template

```
   █████╗  ██████╗ ███████╗███╗   ██╗████████╗██╗ ██████╗
  ██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝██║██╔════╝
  ███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║   ██║██║
  ██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║   ██║██║
  ██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║   ██║╚██████╗
  ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝   ╚═╝ ╚═════╝
              M O N O R E P O   T E M P L A T E
```

[![CI](https://github.com/YXZYSME/agentic-monorepo-template/actions/workflows/ci.yml/badge.svg)](https://github.com/YXZYSME/agentic-monorepo-template/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![AGENTS.md](https://img.shields.io/badge/standard-AGENTS.md-purple.svg)](AGENTS.md)

Production-grade monorepo template for building agentic AI applications with **LangGraph**, **AutoGen/AG2**, **CrewAI**, and **OpenAI Agents SDK**. Follows the [AGENTS.md](https://asdlc.io) standard and [Agent Skills Standard](https://github.com/microsoft/agent-framework) conventions.

---

## Architecture

```mermaid
graph TB
    subgraph Agents["🤖 Agents"]
        R[Researcher]
        C[Coder]
        V[Reviewer]
    end

    subgraph Workflows["⚡ Workflows"]
        SEQ[Sequential]
        PAR[Parallel]
        SUP[Supervisor]
        SWM[Swarm]
    end

    subgraph Tools["🔧 Tools"]
        WS[Web Search]
        CE[Code Executor]
        FM[File Manager]
        MCP[MCP Client]
    end

    subgraph Memory["🧠 Memory"]
        ST[Short-Term]
        LT[Long-Term / Vector DB]
        SS[Shared State]
    end

    subgraph Support["🛡️ Support"]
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

## Quickstart

```bash
# 1. Clone and install
git clone https://github.com/YXZYSME/agentic-monorepo-template.git
cd agentic-monorepo-template
make install-all

# 2. Configure environment
cp .env.example .env
# Edit .env with your API keys

# 3. Run an example
make run
```

## Framework Comparison

| Feature                  | LangGraph          | AutoGen/AG2        | CrewAI             | OpenAI Agents SDK  |
|--------------------------|--------------------|--------------------|--------------------|--------------------|
| **Architecture**         | Graph-based        | Event-driven       | Role-based         | Handoff-based      |
| **State Management**     | Checkpointed       | Message-based      | Shared memory      | Context variables   |
| **Multi-Agent**          | StateGraph nodes   | GroupChat / Teams   | Crews & Tasks      | Agent handoffs     |
| **Tool Calling**         | Native bind_tools  | FunctionTool       | @tool decorator    | function_tool      |
| **Human-in-the-Loop**    | interrupt_before   | UserProxyAgent     | human_input=True   | Handoff to human   |
| **Streaming**            | astream_events     | Streaming runtime  | Verbose callbacks  | Stream events      |
| **Persistence**          | MemorySaver / SQL  | Custom             | Built-in memory    | External           |
| **Best For**             | Complex workflows  | Research teams     | Business processes | Simple agents      |

## Project Structure

```
├── agents/          # Agent definitions with personas and prompts
├── skills/          # Reusable skill modules (SKILL.md standard)
├── tools/           # External tool integrations
├── workflows/       # Orchestration patterns
├── memory/          # State & memory management
├── examples/        # Framework-specific working examples
│   ├── langgraph/   # ReAct, supervisor, HITL, stateful workflows
│   ├── autogen/     # Two-agent, group chat, tool use, events
│   ├── crewai/      # Role-based crews, sequential process
│   └── openai_agents/ # Basic agent, multi-agent handoff
├── evals/           # Evaluation & benchmarking
├── observability/   # Tracing, logging, metrics
├── guardrails/      # Safety & validation
├── config/          # Configuration management
├── docs/            # Comprehensive documentation
├── tests/           # Unit, integration, e2e tests
└── scripts/         # Dev tooling & scaffolding
```

## Creating a New Agent

```bash
make new-agent NAME=planner
```

This scaffolds a new agent directory at `agents/planner/` with:
- `agent.py` — Agent implementation extending `BaseAgent`
- `prompts.py` — System prompts and templates
- `config.yaml` — Agent-specific configuration
- `__init__.py` — Module exports

## Creating a New Skill

```bash
make new-skill NAME=data-analysis
```

This scaffolds a new skill at `skills/data-analysis/` with:
- `SKILL.md` — Skill definition with YAML frontmatter
- `scripts/` — Implementation scripts
- `references/` — Reference documentation

## Documentation

| Document                                          | Description                        |
|---------------------------------------------------|------------------------------------|
| [Architecture](docs/architecture.md)              | System design & component overview |
| [Getting Started](docs/getting-started.md)        | Setup & first steps                |
| [Agent Development](docs/agent-development.md)    | Building custom agents             |
| [Skill Development](docs/skill-development.md)    | Creating reusable skills           |
| [Workflow Patterns](docs/workflow-patterns.md)     | Orchestration guide                |
| [Deployment](docs/deployment.md)                  | Production deployment              |
| [Safety: Throttle](docs/safety/THROTTLE.md)       | Rate limiting                      |
| [Safety: Escalate](docs/safety/ESCALATE.md)       | Human-in-the-loop                  |
| [Safety: Killswitch](docs/safety/KILLSWITCH.md)   | Emergency shutdown                 |

## Development

```bash
make install       # Install core deps
make install-all   # Install all framework extras
make test          # Run tests
make lint          # Lint with ruff + mypy
make format        # Auto-format code
make docker-up     # Start dev services (Redis, Postgres, ChromaDB)
make clean         # Clean caches
```

## License

[MIT](LICENSE)
