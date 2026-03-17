# Deployment

This guide covers deploying the Agentic Monorepo Template to production, including containerization, environment configuration, scaling, monitoring, and security.

## Environments

The template ships with three environment configurations in `config/environments/`:

| Environment | Config File | Debug | Log Level | Budget |
|---|---|---|---|---|
| Development | `development.yaml` | `true` | `DEBUG` | $2.00 |
| Staging | `staging.yaml` | `false` | `INFO` | $10.00 |
| Production | `production.yaml` | `false` | `WARNING` | $50.00 |

Set the active environment via the `ENVIRONMENT` variable:

```bash
export ENVIRONMENT=production
```

## Infrastructure

### Required Services

```mermaid
graph TB
    App[Agent Application] --> Redis[Redis 7+]
    App --> Postgres[PostgreSQL 16+]
    App --> Chroma[ChromaDB]
    App --> LLM[LLM Provider API]

    Redis -->|Session cache| App
    Postgres -->|Persistent storage| App
    Chroma -->|Vector embeddings| App
```

### Local Development

Start all infrastructure services with Docker Compose:

```bash
make docker-up
```

This launches:

- **Redis** on port 6379 -- session caching and shared state
- **PostgreSQL** on port 5432 -- persistent storage (user: `postgres`, password: `postgres`, database: `agents`)
- **ChromaDB** on port 8000 -- vector store for long-term memory

Shut down:

```bash
make docker-down
```

All three services are optional. The codebase includes graceful fallbacks (e.g., `LongTermMemory` falls back to an in-memory dict when ChromaDB is unavailable).

### Environment Variables

Copy `.env.example` to `.env` and configure:

```bash
# LLM Providers (at least one required)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...

# Search (optional)
TAVILY_API_KEY=tvly-...
SERPER_API_KEY=...

# Infrastructure
REDIS_URL=redis://localhost:6379
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/agents
CHROMA_HOST=localhost
CHROMA_PORT=8000

# Runtime
ENVIRONMENT=development
LOG_LEVEL=INFO
```

## Docker Containerization

### Application Dockerfile

```dockerfile
# Dockerfile
FROM python:3.12-slim AS base

# Install system dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

# Install uv
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

WORKDIR /app

# Copy dependency files first (for layer caching)
COPY pyproject.toml uv.lock* ./

# Install dependencies (production only, no dev extras)
RUN uv sync --no-dev

# Copy application code
COPY agents/ agents/
COPY tools/ tools/
COPY workflows/ workflows/
COPY memory/ memory/
COPY skills/ skills/
COPY guardrails/ guardrails/
COPY observability/ observability/
COPY config/ config/

# Non-root user for security
RUN useradd --create-home agent
USER agent

CMD ["uv", "run", "python", "-m", "your_entrypoint"]
```

Build and run:

```bash
docker build -t agentic-app .
docker run --env-file .env agentic-app
```

### Docker Compose (Full Stack)

The included `docker-compose.yml` provides infrastructure services. Add your application:

```yaml
services:
  app:
    build: .
    env_file: .env
    depends_on:
      redis:
        condition: service_healthy
      postgres:
        condition: service_healthy
      chromadb:
        condition: service_started
    ports:
      - "8080:8080"
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: "2.0"
          memory: 4G
```

## Cloud Deployment

### AWS

**ECS/Fargate** is recommended for containerized agent workloads:

1. Push image to ECR.
2. Use managed services for infrastructure:
   - **ElastiCache** for Redis
   - **RDS** for PostgreSQL
   - **Secrets Manager** for API keys

### GCP

**Cloud Run** works well for request-driven agent workloads:

```bash
gcloud run deploy agentic-app \
  --image gcr.io/PROJECT/agentic-app \
  --set-env-vars ENVIRONMENT=production \
  --set-secrets OPENAI_API_KEY=openai-key:latest
```

Use **Memorystore** for Redis and **Cloud SQL** for PostgreSQL.

### Azure

**Container Apps** with managed identity:

```bash
az containerapp create \
  --name agentic-app \
  --resource-group rg-agents \
  --image agentic-app:latest \
  --env-vars ENVIRONMENT=production
```

Use **Azure Cache for Redis** and **Azure Database for PostgreSQL**.

## Configuration Management

### Settings Hierarchy

Configuration loads from multiple sources with this precedence (highest first):

1. Environment variables
2. `.env` file
3. Environment YAML config (`config/environments/<env>.yaml`)
4. Agent `config.yaml` defaults
5. Default values in code

### Secrets Management

**Never commit secrets to the repository.** Use:

- `.env` file (local development only, gitignored)
- Cloud secret managers (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault)
- CI/CD secret variables (GitHub Actions secrets)

The guardrails module includes `OutputValidator` which detects and redacts secrets that might leak through agent outputs.

## Scaling Considerations

### Horizontal Scaling

- **Stateless agents**: `BaseAgent` instances hold only in-memory conversation history. For distributed deployments, persist state to Redis or PostgreSQL.
- **Shared state via Redis**: Replace the in-process `SharedState` with a Redis-backed implementation for cross-instance communication.
- **Vector DB as a service**: ChromaDB runs as a standalone service, accessible by all application instances.

### Concurrency Tuning

Use `ParallelWorkflow.max_concurrency` to limit simultaneous LLM calls:

```python
workflow = ParallelWorkflow(agents=agents, max_concurrency=5)
```

Tune based on LLM API rate limits, available memory, and external tool rate limits.

### Memory Management

Long-running agents accumulate conversation history. Set limits:

```python
memory = ShortTermMemory(max_entries=1000)  # LRU eviction
```

### Cost Control

Monitor token usage with `BudgetLimiter` and set per-session caps:

```yaml
budget:
  max_tokens: 500000
  max_cost_usd: 50.00
```

## Observability in Production

### Structured Logging

Production uses JSON log format for machine parsing:

```python
from observability.logger import configure_logging

configure_logging(level="WARNING", json_output=True)
```

### Distributed Tracing

Enable OpenTelemetry tracing for workflow execution tracking:

```python
from observability.tracer import Tracer

tracer = Tracer(service_name="agent-workflow", enable_otel=True)

async with tracer.span("research-task") as span:
    span.attributes["query"] = query
    result = await researcher.run(query)
```

When `enable_otel=True`, spans are exported via OTLP to your configured collector (Jaeger, Zipkin, Datadog, etc.).

### Metrics

The `MetricsCollector` tracks operational metrics:

```python
from observability.metrics import MetricsCollector

metrics = MetricsCollector()
metrics.increment("agent.requests", tags={"agent": "researcher"})
metrics.histogram("agent.latency_ms", 250.5, tags={"agent": "researcher"})
metrics.gauge("agent.tokens_used", 1500, tags={"model": "gpt-4o"})
```

### Recommended Alerts

| Metric | Alert Threshold |
|---|---|
| `agent.requests` rate | Sudden drop (>50% decrease over 5 min) |
| `agent.latency_ms` p95 | Above 30,000 ms |
| `agent.errors` | More than 10 per minute |
| `budget.tokens_used` | Above 80% of `max_tokens` |
| `budget.cost_usd` | Above 80% of `max_cost_usd` |

## CI/CD

### GitHub Actions

The template includes two workflows:

**CI** (`.github/workflows/ci.yml`):
- Runs on every push and PR
- Lint job: `ruff check`, `ruff format`, `mypy`
- Test job: `pytest` on Python 3.11 and 3.12

**Release** (`.github/workflows/release.yml`):
- Triggered by version tags (`v*`)
- Builds the package
- Creates a GitHub Release with artifacts

### Release Process

```bash
# 1. Update version in pyproject.toml
# 2. Commit and tag
git tag v1.0.0
git push origin v1.0.0
# 3. GitHub Actions creates the release automatically
```

## Security Checklist

- [ ] API keys stored in environment variables or secret manager, never in code
- [ ] `.env` file excluded from version control
- [ ] `InputValidator` enabled with `block_injections=True`
- [ ] `OutputValidator` enabled with `block_secrets=True` (and `block_pii=True` if handling user data)
- [ ] `BudgetLimiter` configured with appropriate thresholds
- [ ] `CodeExecutorTool` timeout and output size limits set
- [ ] `FileManagerTool` workspace root restricted to safe directory
- [ ] Redis authentication enabled (`requirepass`)
- [ ] PostgreSQL using strong passwords
- [ ] Docker containers running as non-root user
- [ ] Network access restricted to necessary ports

## Next Steps

- [Architecture](architecture.md) -- Understand the full system design.
- [Safety: Throttle](safety/THROTTLE.md) -- Configure rate limits for production.
- [Safety: Escalate](safety/ESCALATE.md) -- Set up human-in-the-loop approvals.
- [Safety: Killswitch](safety/KILLSWITCH.md) -- Configure emergency shutdown procedures.
