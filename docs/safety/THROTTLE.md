# THROTTLE -- Rate Limiting Specification

This document specifies the rate-limiting mechanisms that prevent runaway agent executions, control costs, and enforce fair resource usage across the Agentic Monorepo Template.

## Overview

Rate limiting operates at three levels:

1. **Token rate limits** -- Cap the total number of LLM tokens consumed.
2. **Cost rate limits** -- Cap the estimated monetary cost of LLM calls.
3. **Request rate limits** -- Cap the number of API calls per time window.

These limits can be applied per-agent, per-workflow, or globally.

## Token Rate Limits

Token limits control how many LLM tokens an agent or workflow can consume before being throttled.

### Configuration

Token limits are set in two places:

**Per-environment** (`config/environments/*.yaml`):

```yaml
budget:
  max_tokens: 500000         # Global token limit for the entire session
```

**Per-agent (programmatic)**:

```python
from guardrails.budget_limiter import BudgetLimiter

# Per-agent budget
researcher_budget = BudgetLimiter(max_tokens=50_000, max_cost_usd=5.00)
coder_budget = BudgetLimiter(max_tokens=100_000, max_cost_usd=10.00)
```

### Token Tracking

After each LLM call, record the usage:

```python
budget.record_usage(
    input_tokens=500,
    output_tokens=200,
    model="gpt-4o",
)
```

The `BudgetLimiter` tracks cumulative token counts across all recorded calls.

### Enforcement

Before each LLM call, check the budget:

```python
try:
    budget.check_budget()
    # Proceed with the LLM call
except BudgetExceededError as e:
    # Token or cost limit exceeded
    logger.error("Budget exceeded: %s", e)
    # Gracefully terminate the agent's execution
```

`check_budget()` raises `BudgetExceededError` when either the token limit or cost limit is exceeded.

### Default Limits by Environment

| Environment | Max Tokens | Rationale |
|---|---|---|
| Development | 50,000 | Keeps dev costs minimal |
| Staging | 100,000 | Enough for integration testing |
| Production | 500,000 | Full operational capacity |

## Cost Rate Limits

Cost limits estimate the monetary cost of LLM calls using per-model pricing tables and enforce a maximum spend.

### Model Pricing Table

The `BudgetLimiter` includes pricing data for supported models (cost per 1 million tokens):

| Model | Input Cost (per 1M tokens) | Output Cost (per 1M tokens) |
|---|---|---|
| `gpt-4o` | $2.50 | $10.00 |
| `gpt-4o-mini` | $0.15 | $0.60 |
| `gpt-4-turbo` | $10.00 | $30.00 |
| `claude-sonnet-4-20250514` | $3.00 | $15.00 |
| `claude-opus-4-20250514` | $15.00 | $75.00 |
| `claude-haiku-3-5` | $0.80 | $4.00 |

For unrecognized models, the limiter defaults to $5.00 / $15.00 per 1M tokens (input/output).

### Cost Configuration

```yaml
# config/environments/production.yaml
budget:
  max_cost_usd: 50.00
```

Or programmatically:

```python
budget = BudgetLimiter(max_cost_usd=50.00)
```

### Default Cost Limits by Environment

| Environment | Max Cost (USD) | Rationale |
|---|---|---|
| Development | $2.00 | Prevent accidental large bills during dev |
| Staging | $10.00 | Allow thorough testing within bounds |
| Production | $50.00 | Operational budget per session/workflow |

### Cost Monitoring

Query the current budget status at any time:

```python
status = budget.status
print(f"Tokens used: {status.tokens_used:,}")
print(f"Tokens remaining: {status.tokens_remaining:,}")
print(f"Cost used: ${status.cost_used:.4f}")
print(f"Cost remaining: ${status.cost_remaining:.4f}")
print(f"Within budget: {status.is_within_budget}")
```

The `BudgetStatus` dataclass contains:

| Field | Type | Description |
|---|---|---|
| `tokens_used` | `int` | Total tokens consumed so far |
| `tokens_remaining` | `int` | Tokens left before limit |
| `cost_used` | `float` | Estimated cost so far (USD) |
| `cost_remaining` | `float` | Estimated cost remaining before limit |
| `is_within_budget` | `bool` | `True` if both limits are satisfied |

## Per-Agent and Per-Workflow Limits

### Per-Agent Limits

Assign individual budgets to each agent to prevent a single agent from consuming disproportionate resources:

```python
from guardrails.budget_limiter import BudgetLimiter

agent_budgets = {
    "researcher": BudgetLimiter(max_tokens=30_000, max_cost_usd=3.00),
    "coder": BudgetLimiter(max_tokens=80_000, max_cost_usd=8.00),
    "reviewer": BudgetLimiter(max_tokens=20_000, max_cost_usd=2.00),
}

# Before an agent makes an LLM call:
agent_budgets[agent.name].check_budget()

# After the call:
agent_budgets[agent.name].record_usage(
    input_tokens=usage.prompt_tokens,
    output_tokens=usage.completion_tokens,
    model=agent.config.model,
)
```

### Per-Workflow Limits

Apply a budget to an entire workflow that spans all agents within it:

```python
workflow_budget = BudgetLimiter(max_tokens=200_000, max_cost_usd=20.00)

# Check workflow budget before each agent step
workflow_budget.check_budget()

# Record all agent usage against the workflow budget
workflow_budget.record_usage(
    input_tokens=step_input_tokens,
    output_tokens=step_output_tokens,
    model=model_name,
)
```

### Layered Limits

You can combine per-agent and per-workflow limits. Both must pass for execution to continue:

```python
# Both the agent's personal budget AND the workflow budget must be satisfied
agent_budgets[agent.name].check_budget()
workflow_budget.check_budget()
```

## Concurrency Limits

### Parallel Workflows

The `ParallelWorkflow` uses `asyncio.Semaphore` to limit concurrent agent executions:

```python
workflow = ParallelWorkflow(
    agents=agents,
    max_concurrency=3,  # max 3 agents running simultaneously
)
```

### Supervisor Loop Limits

The `SupervisorWorkflow` enforces a maximum number of delegation rounds:

```python
workflow = SupervisorWorkflow(
    supervisor=manager,
    workers=workers,
    max_rounds=10,  # force completion after 10 rounds
)
```

### Recommended Concurrency by Provider

| Provider | Recommended Max Concurrency | Notes |
|---|---|---|
| OpenAI | 5 | Tier-dependent rate limits |
| Anthropic | 3 | Lower default RPM |

## Input and Output Size Limits

The `InputValidator` enforces maximum input length:

```yaml
# config/environments/production.yaml
guardrails:
  input_max_length: 50000
  output_max_length: 100000
```

```python
from guardrails.input_validator import InputValidator

validator = InputValidator(max_length=50_000)
result = validator.validate(user_input)
if not result.is_valid:
    # Input was rejected (prompt injection, too long, etc.)
    handle_rejection(result.warnings)
```

## Memory Limits

### Short-Term Memory

The `ShortTermMemory` uses LRU eviction to bound memory usage:

```python
from memory.short_term import ShortTermMemory

memory = ShortTermMemory(max_entries=1000)  # evicts oldest when full
```

### Long-Term Memory

ChromaDB collections should be periodically pruned. Set collection-level limits in your deployment configuration.

## Monitoring

Track throttle events with the metrics collector:

```python
from observability.metrics import MetricsCollector

metrics = MetricsCollector()
metrics.increment("throttle.budget_exceeded", tags={"model": "gpt-4o"})
metrics.increment("throttle.input_rejected", tags={"reason": "too_long"})
metrics.histogram("throttle.tokens_used", token_count)
```

### Alerts

Set up monitoring alerts for:

- Token usage exceeding 80% of budget
- Cost approaching daily/monthly limits
- Supervisor workflows hitting `max_rounds`
- Memory eviction rate exceeding threshold

## Behavior on Limit Exceeded

When any limit is exceeded:

1. `BudgetLimiter.check_budget()` raises `BudgetExceededError`.
2. The calling code (agent or workflow) should catch the exception and terminate gracefully.
3. The workflow returns a `WorkflowResult` with `success=False` and an error message.
4. The event is logged at ERROR level for monitoring.
5. If the killswitch is configured, it may trigger an emergency shutdown. See [KILLSWITCH.md](KILLSWITCH.md).

## Related Documents

- [ESCALATE.md](ESCALATE.md) -- When budget approaches limits, escalate to a human.
- [KILLSWITCH.md](KILLSWITCH.md) -- Emergency shutdown when budgets are exceeded.
- [Deployment](../deployment.md) -- Production configuration of budget limits.
