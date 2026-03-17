# Getting Started

This guide walks you through setting up the Agentic Monorepo Template, configuring your environment, and running your first agent.

## Prerequisites

Before you begin, ensure you have the following installed:

| Requirement | Minimum Version | Purpose |
|---|---|---|
| Python | 3.11+ | Runtime for all agent code |
| uv | Latest | Fast Python package manager (installed automatically by setup script if missing) |
| Docker | 20.10+ | Runs dev services (Redis, PostgreSQL, ChromaDB). Optional but recommended |
| Docker Compose | 2.0+ | Orchestrates dev service containers |
| Git | 2.30+ | Version control |

You will also need API keys for at least one LLM provider:

- **OpenAI**: Required for LangGraph and OpenAI Agents SDK examples. Get a key at [platform.openai.com](https://platform.openai.com/api-keys).
- **Anthropic**: Optional, for Claude-based agents. Get a key at [console.anthropic.com](https://console.anthropic.com/).
- **Tavily or Serper**: Optional, for the web search tool. Get keys at [tavily.com](https://tavily.com/) or [serper.dev](https://serper.dev/).

## Clone and Install

### Option A: Automated Setup

```bash
# Clone the repository
git clone https://github.com/YXZYSME/agentic-monorepo-template.git
cd agentic-monorepo-template

# Run the setup script (checks prerequisites, installs deps, creates .env)
bash scripts/setup.sh
```

The setup script will:

1. Verify your Python version is 3.11 or higher.
2. Install `uv` if it is not already present.
3. Run `uv sync --all-extras` to install all dependencies including every framework.
4. Create a `.env` file from `.env.example` if one does not exist.
5. Check for Docker availability and advise accordingly.

### Option B: Manual Setup

```bash
# Clone
git clone https://github.com/YXZYSME/agentic-monorepo-template.git
cd agentic-monorepo-template

# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install core dependencies only
make install

# Or install everything (all frameworks + dev tools)
make install-all
```

### Installing Specific Frameworks

If you only need one framework, install its extra individually:

```bash
# LangGraph only
uv sync --extra langgraph

# AutoGen/AG2 only
uv sync --extra autogen

# CrewAI only
uv sync --extra crewai

# OpenAI Agents SDK only
uv sync --extra openai

# Observability stack (OpenTelemetry)
uv sync --extra observability

# Vector database (ChromaDB)
uv sync --extra vector
```

## Environment Configuration

Copy the example environment file and fill in your API keys:

```bash
cp .env.example .env
```

Open `.env` in your editor and set the required values:

```bash
# Required: At least one LLM provider
OPENAI_API_KEY=sk-your-openai-key-here
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key-here

# Optional: Web search
TAVILY_API_KEY=tvly-your-tavily-key-here
SERPER_API_KEY=your-serper-key-here

# Optional: Infrastructure (defaults work for local Docker)
REDIS_URL=redis://localhost:6379
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/agents
CHROMA_HOST=localhost
CHROMA_PORT=8000
```

The application uses `python-dotenv` to load these values at runtime. In production, set them as real environment variables instead of using a `.env` file.

## Starting Dev Services

The monorepo uses three containerized services for development. Start them with:

```bash
make docker-up
```

This runs `docker compose up -d` and starts:

| Service | Port | Health Check |
|---|---|---|
| Redis 7 | localhost:6379 | `redis-cli ping` |
| PostgreSQL 16 | localhost:5432 | `pg_isready` |
| ChromaDB | localhost:8000 | HTTP ready |

Default PostgreSQL credentials are `postgres` / `postgres` with database `agents`.

To stop the services:

```bash
make docker-down
```

These services are optional. The codebase includes fallbacks:

- `LongTermMemory` falls back to an in-memory dictionary when ChromaDB is unreachable.
- `SharedState` uses local `asyncio.Lock`-protected dicts (Redis-backed mode is for distributed deployments).

## Running Your First Example

The default example is a LangGraph ReAct agent that uses tool calling:

```bash
make run
```

This runs `python -m examples.langgraph.react_agent`, which:

1. Loads your `.env` file.
2. Creates a `ChatOpenAI` instance with your OpenAI key.
3. Binds `web_search` and `calculator` tools.
4. Sends a sample query and prints the reasoning trace.

### Other Examples

Run framework-specific examples directly:

```bash
# LangGraph: Multi-agent supervisor
uv run python -m examples.langgraph.multi_agent_supervisor

# LangGraph: Human-in-the-loop
uv run python -m examples.langgraph.human_in_the_loop

# LangGraph: Stateful workflow
uv run python -m examples.langgraph.stateful_workflow

# AutoGen: Two-agent chat
uv run python -m examples.autogen.two_agent_chat

# AutoGen: Group chat
uv run python -m examples.autogen.group_chat

# AutoGen: Tool use
uv run python -m examples.autogen.tool_use_agent

# CrewAI: Role-based crew
uv run python -m examples.crewai.role_based_crew

# CrewAI: Sequential process
uv run python -m examples.crewai.sequential_process

# OpenAI Agents: Basic agent
uv run python -m examples.openai_agents.basic_agent

# OpenAI Agents: Multi-agent handoff
uv run python -m examples.openai_agents.multi_agent_handoff
```

## Using the Base Classes Directly

You can also use the monorepo's base classes without any specific framework:

```python
import asyncio
from agents.researcher import ResearcherAgent
from agents.coder import CoderAgent
from workflows.sequential import SequentialWorkflow

async def main():
    researcher = ResearcherAgent()
    coder = CoderAgent()

    workflow = SequentialWorkflow(
        agents=[researcher, coder],
        name="research-then-code",
    )

    async with workflow:
        result = await workflow.run("Build a CLI tool for parsing CSV files")
        print(f"Success: {result.success}")
        for step in result.steps:
            print(f"  [{step.agent_name}] {step.status}")

asyncio.run(main())
```

## Development Commands

The `Makefile` provides all common development commands:

| Command | Description |
|---|---|
| `make install` | Install core dependencies via `uv sync` |
| `make install-all` | Install all dependencies including all framework extras |
| `make test` | Run pytest test suite (`tests/` directory) |
| `make lint` | Run ruff check and mypy type checking |
| `make format` | Auto-format code with ruff |
| `make run` | Run the default LangGraph ReAct example |
| `make new-agent NAME=x` | Scaffold a new agent directory |
| `make new-skill NAME=x` | Scaffold a new skill directory |
| `make docker-up` | Start Redis, PostgreSQL, and ChromaDB containers |
| `make docker-down` | Stop dev service containers |
| `make clean` | Remove `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache` |

## Verifying Your Setup

Run the test suite to confirm everything is working:

```bash
make test
```

Then check linting:

```bash
make lint
```

If both pass, your environment is ready. Proceed to [Agent Development](agent-development.md) to build your first custom agent or [Workflow Patterns](workflow-patterns.md) to learn about orchestration.

## Troubleshooting

### `uv` not found after installation

Add `~/.local/bin` to your `PATH`:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Add this line to your shell profile (`~/.bashrc`, `~/.zshrc`, etc.) to make it permanent.

### Python version too old

The project requires Python 3.11+. Check your version:

```bash
python3 --version
```

Use [pyenv](https://github.com/pyenv/pyenv) to install a newer version if needed:

```bash
pyenv install 3.12.0
pyenv local 3.12.0
```

### Docker compose fails to start

Ensure Docker is running and you have permissions:

```bash
docker info
```

If you see a permissions error on Linux, add your user to the `docker` group:

```bash
sudo usermod -aG docker $USER
# Log out and back in for the change to take effect
```

### OpenAI API key errors

Verify your key is set correctly:

```bash
grep OPENAI_API_KEY .env
```

Ensure there are no leading/trailing spaces or quotes around the key value.

### ChromaDB connection refused

If `LongTermMemory` logs a fallback warning, ensure the ChromaDB container is running:

```bash
docker compose ps
```

If it shows as unhealthy, check its logs:

```bash
docker compose logs chromadb
```
