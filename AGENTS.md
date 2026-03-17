# AGENTS.md — Agentic Monorepo Template

> Standard: [ASDLC.io](https://asdlc.io) v1.0

## Mission

This repository is a production-grade monorepo template for building agentic AI applications. It provides standardized base classes, workflow patterns, and tool integrations across multiple frameworks (LangGraph, AutoGen/AG2, CrewAI, OpenAI Agents SDK). Agents working in this codebase should follow Python best practices, maintain type safety, and ensure all changes pass lint and test gates before committing.

## Toolchain Registry

| Intent       | Command                        | Notes                                 |
|-------------|-------------------------------|---------------------------------------|
| Install     | `make install`                | Core deps only via `uv sync`          |
| Install All | `make install-all`            | All framework extras                  |
| Test        | `make test`                   | `pytest tests/ -v --tb=short`         |
| Lint        | `make lint`                   | `ruff check . && mypy .`             |
| Format      | `make format`                 | `ruff format . && ruff check --fix .` |
| Run         | `make run`                    | Default LangGraph example             |
| New Agent   | `make new-agent NAME=<name>`  | Scaffold agent from template          |
| New Skill   | `make new-skill NAME=<name>`  | Scaffold skill from template          |
| Clean       | `make clean`                  | Remove caches and build artifacts     |
| Docker Up   | `make docker-up`              | Start Redis, Postgres, ChromaDB       |
| Docker Down | `make docker-down`            | Stop dev services                     |

## Judgment Boundaries

### NEVER (autonomous — do not ask)
- Run `make format` before committing
- Run `make lint` and fix all warnings
- Add type hints to all function signatures
- Use `from __future__ import annotations` in every Python file
- Follow existing import ordering conventions
- Write docstrings on all public classes and methods

### ASK (confirm with the user first)
- Adding new dependencies to `pyproject.toml`
- Creating new top-level directories
- Modifying CI workflows (`.github/workflows/`)
- Changing base class interfaces (`agents/base.py`, `tools/base.py`, etc.)
- Modifying environment variable requirements (`.env.example`)

### ALWAYS (require explicit human instruction)
- Deleting agents, skills, or workflow modules
- Changing the monorepo structure or conventions
- Modifying safety guardrails (`guardrails/`, `docs/safety/`)
- Upgrading major dependency versions
- Modifying deployment configurations

## Available Personas

| Persona      | Path                      | Purpose                                      |
|-------------|--------------------------|----------------------------------------------|
| Researcher  | `agents/researcher/`     | Information gathering, web search, analysis   |
| Coder       | `agents/coder/`          | Code generation, review, refactoring          |
| Reviewer    | `agents/reviewer/`       | Code review, quality assurance, testing       |

## Context Map

```yaml
monorepo:
  agents/:          # Agent definitions with personas and prompts
  skills/:          # Reusable skill modules (SKILL.md standard)
  tools/:           # External tool integrations (search, code exec, MCP)
  workflows/:       # Orchestration patterns (sequential, parallel, supervisor, swarm)
  memory/:          # State management (short-term, long-term, shared)
  examples/:        # Framework-specific working examples
    langgraph/:     # LangGraph ReAct, supervisor, HITL, stateful
    autogen/:       # AutoGen two-agent, group chat, tool use, events
    crewai/:        # CrewAI role-based crews, sequential process
    openai_agents/: # OpenAI Agents SDK basic + handoff
  evals/:           # Evaluation framework and benchmarks
  observability/:   # Tracing (OpenTelemetry), logging, metrics
  guardrails/:      # Input/output validation, budget limiting
  config/:          # Pydantic settings, model configs, environments
  docs/:            # Architecture, guides, safety specs
  tests/:           # Unit, integration, end-to-end tests
  scripts/:         # Dev tooling (setup, scaffolding)
```

## Code Conventions

- **Python**: 3.11+, type hints everywhere, `from __future__ import annotations`
- **Style**: ruff defaults, 99-char line length
- **Async**: Prefer async/await; all base classes support async
- **Config**: Pydantic `BaseSettings` for environment config, YAML for static config
- **Logging**: `structlog` for structured JSON logging
- **Testing**: pytest with async support, fixtures in `conftest.py`
- **Imports**: Sort with ruff isort, first-party packages declared in `pyproject.toml`
