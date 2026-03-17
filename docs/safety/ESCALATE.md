# ESCALATE -- Human-in-the-Loop Specification

This document specifies when and how agentic workflows should escalate decisions to a human operator, the available escalation channels, the approval workflow, and how timeouts are handled.

## Overview

Not every decision should be made autonomously. The escalation system provides structured checkpoints where agents pause execution and request human review before proceeding. This is critical for:

- Operations that are irreversible or high-impact.
- Situations where the agent's confidence is low.
- Actions that could affect production systems, user data, or incur significant cost.
- Compliance and audit requirements.

## Escalation Tiers

### Tier 1 -- Informational (Non-blocking)

Agent continues execution but notifies a human asynchronously.

| Trigger | Example |
|---|---|
| Confidence below threshold | Agent is less than 70% confident in its response |
| Unexpected but safe state | API returned a deprecated field |
| Soft budget warning | 80% of run budget consumed |

### Tier 2 -- Approval Required (Blocking)

Agent pauses execution and waits for human approval before continuing.

| Trigger | Example |
|---|---|
| Destructive action | Deleting files, dropping tables, force-pushing |
| External side effect | Sending emails, posting to APIs, creating PRs |
| Cost threshold | Single LLM call estimated at more than $1.00 |
| Ambiguous instruction | Cannot determine user intent with sufficient confidence |
| First-time action | Agent performing an action type it has not done before |

### Tier 3 -- Immediate Halt (Emergency)

Agent stops all work immediately and alerts the operator.

| Trigger | Example |
|---|---|
| Safety boundary violated | Prompt injection detected in output |
| Budget hard limit hit | Run cost exceeds `max_cost_usd` |
| Infinite loop detected | Same action repeated more than 5 times with no progress |
| Data leak risk | PII or secrets detected in outbound payload |

## When to Escalate

### Mandatory Escalation Triggers

These conditions must always trigger escalation. Agents should not proceed without human approval:

| Trigger | Description |
|---|---|
| **Sensitive data access** | Reading, writing, or deleting user data, credentials, or PII |
| **Production deployment** | Any action that modifies a production system |
| **Budget threshold** | Token or cost usage exceeds a configurable warning threshold (e.g., 80% of limit) |
| **External communication** | Sending emails, messages, or API calls that affect external systems |
| **Destructive operations** | Deleting files, dropping tables, resetting state |
| **Security-sensitive actions** | Modifying access controls, secrets, or authentication |

### Confidence-Based Escalation

Agents should escalate when their confidence in a decision falls below a configurable threshold:

```python
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EscalationTier(Enum):
    INFORMATIONAL = 1
    APPROVAL_REQUIRED = 2
    IMMEDIATE_HALT = 3


@dataclass
class EscalationDecision:
    """Result of evaluating whether an action requires escalation."""

    should_escalate: bool
    tier: EscalationTier
    reasons: list[str]
    action: str


@dataclass
class EscalationEvent:
    """Structured escalation event for human review."""

    tier: EscalationTier
    agent_name: str
    reason: str
    context: dict              # Current state, recent actions, relevant data
    suggested_actions: list[str]  # What the agent thinks should happen
    timeout_seconds: int | None = None


class EscalationPolicy:
    """Determines when an agent should escalate to a human."""

    def __init__(
        self,
        *,
        confidence_threshold: float = 0.7,
        budget_warning_pct: float = 0.8,
        always_escalate_patterns: list[str] | None = None,
    ) -> None:
        self.confidence_threshold = confidence_threshold
        self.budget_warning_pct = budget_warning_pct
        self.always_escalate_patterns = always_escalate_patterns or [
            "delete", "drop", "remove", "deploy", "production",
        ]

    def should_escalate(
        self,
        *,
        action: str,
        confidence: float = 1.0,
        budget_usage_pct: float = 0.0,
    ) -> EscalationDecision:
        """Determine if an action requires human approval."""
        reasons = []

        action_lower = action.lower()
        for pattern in self.always_escalate_patterns:
            if pattern in action_lower:
                reasons.append(f"Action matches mandatory pattern: '{pattern}'")

        if confidence < self.confidence_threshold:
            reasons.append(
                f"Confidence {confidence:.0%} below threshold "
                f"{self.confidence_threshold:.0%}"
            )

        if budget_usage_pct >= self.budget_warning_pct:
            reasons.append(
                f"Budget usage {budget_usage_pct:.0%} exceeds warning "
                f"threshold {self.budget_warning_pct:.0%}"
            )

        # Determine tier
        if not reasons:
            tier = EscalationTier.INFORMATIONAL
        elif budget_usage_pct >= 1.0:
            tier = EscalationTier.IMMEDIATE_HALT
        else:
            tier = EscalationTier.APPROVAL_REQUIRED

        return EscalationDecision(
            should_escalate=len(reasons) > 0,
            tier=tier,
            reasons=reasons,
            action=action,
        )
```

## Escalation Channels

The escalation system supports multiple notification channels:

| Channel | Use Case | Latency |
|---|---|---|
| **Console/CLI** | Local development | Immediate |
| **Slack** | Team notifications | Seconds |
| **Email** | Formal approval workflows | Minutes |
| **GitHub Issue** | Code-related decisions | Minutes |
| **PagerDuty** | Urgent production escalations | Seconds |
| **Custom webhook** | Integration with internal tools | Varies |

### Configuration

```yaml
# config/environments/production.yaml
escalation:
  tier_1:
    channels: [slack, dashboard]
    confidence_threshold: 0.70
  tier_2:
    channels: [slack, dashboard]
    timeout_seconds: 300
    default_on_timeout: abort
    cost_threshold_usd: 1.00
  tier_3:
    channels: [pagerduty, slack, sms]
    auto_halt: true
```

### Escalation Message Format

Escalation messages include all context needed for a human to make a decision:

```
ESCALATION REQUEST
==================
Workflow: research-code-review
Agent: coder
Tier: APPROVAL_REQUIRED
Action: Delete existing test file tests/test_api.py before regenerating

Reasons for escalation:
  - Action matches mandatory pattern: 'delete'
  - Confidence 55% below threshold 70%

Context:
  - Workflow step: 3 of 5
  - Budget used: 42% ($21.00 / $50.00)
  - Tokens used: 210,000 / 500,000

Options:
  [APPROVE] Proceed with the action
  [REJECT]  Cancel the action and continue workflow
  [ABORT]   Stop the entire workflow
  [MODIFY]  Modify the action (provide instructions)

Timeout: 5 minutes (default action: abort)
```

## Approval Workflow

### Request-Response Flow

```mermaid
sequenceDiagram
    participant Agent
    participant EscalationSystem
    participant Human
    participant Workflow

    Agent->>EscalationSystem: Request approval (action + context)
    EscalationSystem->>Human: Send notification (Slack/email/console)

    Note over Agent: Execution paused

    alt Human approves
        Human->>EscalationSystem: APPROVE
        EscalationSystem->>Agent: Approved
        Agent->>Workflow: Continue execution
    else Human rejects
        Human->>EscalationSystem: REJECT
        EscalationSystem->>Agent: Rejected
        Agent->>Workflow: Skip action, continue
    else Human aborts
        Human->>EscalationSystem: ABORT
        EscalationSystem->>Workflow: Terminate workflow
    else Timeout
        EscalationSystem->>Agent: Timeout (fallback action)
        Agent->>Workflow: Execute fallback
    end
```

### Response Types

| Response | Effect | When to Use |
|---|---|---|
| **APPROVE** | Agent proceeds with the proposed action | The action is correct and safe |
| **REJECT** | Agent skips the action but the workflow continues | The action is unnecessary or wrong |
| **ABORT** | The entire workflow terminates immediately | The workflow is heading in a dangerous direction |
| **MODIFY** | Agent adjusts the action per human instructions | The action needs changes before proceeding |

### Response Data Structure

```python
@dataclass
class EscalationResponse:
    """Human response to an escalation request."""

    action: str                    # "approve", "reject", "abort", "modify"
    responded_by: str = ""         # Who responded (username, email)
    responded_at: float = 0.0     # Timestamp
    instructions: str = ""         # Additional instructions (for "modify")
    timeout_reached: bool = False  # True if this is an automatic timeout response
```

## Timeout Handling

### Timeout Configuration

Every escalation has a configurable timeout. When the timeout expires without a human response, the system executes the configured fallback action.

| Fallback | Behavior | Risk Level | When to Use |
|---|---|---|---|
| **abort** | Terminate the workflow immediately | Safest | Production, destructive operations |
| **proceed** | Continue with the proposed action | Riskiest | Low-risk actions, development environments |
| **retry** | Re-send the escalation (up to N retries) | Moderate | When the human may have missed the notification |

### Timeout Behavior by Environment

| Environment | Default Timeout | Default Fallback |
|---|---|---|
| Development | 60 seconds | `proceed` (do not block dev iteration) |
| Staging | 300 seconds | `abort` |
| Production | 300 seconds | `abort` |

### Timeout Cascade

For critical operations, configure a timeout cascade that tries multiple channels:

```python
timeout_cascade = [
    {"channel": "slack", "timeout_seconds": 120},        # Try Slack first (2 min)
    {"channel": "email", "timeout_seconds": 180},        # Then email (3 min)
    {"channel": "pagerduty", "timeout_seconds": 60},     # Then PagerDuty (1 min)
]
# If all channels time out, execute the final fallback action (abort).
```

## Integration with AGENTS.md Judgment Boundaries

The escalation tiers map directly to the AGENTS.md judgment boundaries defined for this repository:

| AGENTS.md Boundary | Escalation Tier |
|---|---|
| `NEVER` (autonomous -- do not ask) | No escalation needed |
| `ASK` (confirm with user first) | Tier 2 -- Approval Required |
| `ALWAYS` (require explicit instruction) | Tier 3 -- Immediate Halt if attempted without instruction |

## Integration with Frameworks

Each supported framework has its own human-in-the-loop mechanism:

| Framework | HITL Mechanism | Integration Point |
|---|---|---|
| **LangGraph** | `interrupt_before` / `interrupt_after` | Graph node configuration |
| **AutoGen** | `UserProxyAgent` | Agent configuration |
| **CrewAI** | `human_input=True` | Task or agent setting |
| **OpenAI Agents SDK** | Handoff to human agent | Agent handoff graph |

### LangGraph Example

```python
from langgraph.checkpoint.memory import MemorySaver

# Use interrupt_before for Tier 2 escalation points
graph = workflow.compile(
    checkpointer=MemorySaver(),
    interrupt_before=["execute_action", "send_external"],
)
```

## Audit Trail

All escalation events are logged for audit purposes:

```python
import structlog

logger = structlog.get_logger("escalation")

# Logged when an escalation is triggered
logger.info(
    "escalation_requested",
    workflow="research-code-review",
    agent="coder",
    action="delete tests/test_api.py",
    tier="APPROVAL_REQUIRED",
    reasons=["matches 'delete' pattern", "low confidence"],
    channel="slack",
)

# Logged when a response is received
logger.info(
    "escalation_resolved",
    workflow="research-code-review",
    action="approve",
    responded_by="engineer@company.com",
    response_time_seconds=45,
)
```

These logs enable:

- Tracking how often agents escalate (tuning thresholds).
- Auditing who approved what actions.
- Measuring human response times (optimizing timeout settings).
- Identifying agents that escalate too frequently (improving prompts).

## Related Documents

- [THROTTLE.md](THROTTLE.md) -- Rate limiting that can trigger escalation.
- [KILLSWITCH.md](KILLSWITCH.md) -- Emergency shutdown when escalation fails.
- [Workflow Patterns](../workflow-patterns.md) -- How workflows integrate escalation.
- `AGENTS.md` -- Judgment boundary definitions.
- `examples/langgraph/human_in_the_loop.py` -- Working escalation example.
