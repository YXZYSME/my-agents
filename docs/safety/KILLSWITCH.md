# KILLSWITCH -- Emergency Shutdown Specification

This document specifies the emergency shutdown mechanism for the Agentic Monorepo Template. The killswitch provides a last line of defense when normal rate limiting and escalation procedures are insufficient to prevent harm.

## Overview

When an agent system enters an unrecoverable or dangerous state, the killswitch provides an immediate, reliable shutdown mechanism. This is the last line of defense -- it must work even when other safety systems have failed.

Key principles:

- **Immediate effect** -- Execution stops within seconds, not minutes.
- **State preservation** -- Current state is saved before shutdown so work can be recovered.
- **Clear recovery path** -- Documented procedure to investigate, resolve, and restart.
- **Fail-safe default** -- If the killswitch system itself fails, agents should not continue.

## Activation Triggers

### Automatic Triggers

The killswitch activates automatically when any of these conditions are met:

| Trigger | Threshold | Action |
|---|---|---|
| **Budget breach** | Cost exceeds 2x `max_cost_usd` | Immediate halt |
| **Infinite loop** | Same action repeated more than 10 times in 60 seconds | Immediate halt |
| **Cascade failure** | More than 3 agents in error state simultaneously | System shutdown |
| **Output toxicity** | Safety classifier score above 0.95 | Immediate halt |
| **Data exfiltration** | Outbound payload contains secrets or API keys | Immediate halt + alert |
| **Resource exhaustion** | Memory above 90% or CPU above 95% for 60 seconds | Graceful shutdown |

### Manual Triggers

Operators can trigger the killswitch via:

1. **Signal file**: `touch /tmp/agentic_killswitch`
2. **Environment variable**: `export KILLSWITCH_ACTIVE=true`
3. **Signal**: `SIGUSR1` to the supervisor process
4. **API endpoint** (if running as a service): `POST /killswitch/activate`

## Shutdown Sequence

```
KILLSWITCH ACTIVATED
====================

Phase 1: Immediate Halt (0-2 seconds)
  1. Set global shutdown flag
  2. Cancel in-flight LLM requests
  3. Terminate running subprocesses (code executor, etc.)
  4. Reject new workflow submissions

Phase 2: State Preservation (2-5 seconds)
  5. Save workflow state (completed + in-progress steps)
  6. Save agent conversation histories
  7. Save shared state snapshot
  8. Save budget counters
  9. Flush log buffers

Phase 3: Notification (5-10 seconds)
  10. Log event at CRITICAL level
  11. Send alerts via configured channels
  12. Write post-mortem context to disk
  13. Exit with non-zero status code
```

## Implementation

```python
from __future__ import annotations

import asyncio
import json
import os
import signal
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class ShutdownScope(Enum):
    """Scope of the killswitch activation."""

    AGENT = "agent"       # Single agent
    WORKFLOW = "workflow"  # All agents in a workflow
    SYSTEM = "system"     # Everything


@dataclass
class KillswitchEvent:
    """Recorded when the killswitch is activated."""

    timestamp: float = field(default_factory=time.time)
    reason: str = ""
    scope: ShutdownScope = ShutdownScope.SYSTEM
    trigger: str = "manual"  # manual | automatic | signal
    context: dict = field(default_factory=dict)


class KillswitchActivatedError(Exception):
    """Raised when an operation is attempted while the killswitch is active."""


class Killswitch:
    """Emergency shutdown controller for the agent system."""

    def __init__(
        self,
        *,
        signal_file: str = "/tmp/agentic_killswitch",
    ) -> None:
        self.signal_file = signal_file
        self._active = False
        self._activation_reason = ""
        self._activation_time = 0.0
        self._agents: dict[str, asyncio.Task] = {}
        self._on_activate_callbacks: list = []
        self._event: KillswitchEvent | None = None

    @property
    def is_active(self) -> bool:
        """Check if the killswitch is currently active."""
        return self._active

    def register_agent(self, name: str, task: asyncio.Task) -> None:
        """Register a running agent task for managed shutdown."""
        self._agents[name] = task

    def register_callback(self, callback) -> None:
        """Register a callback to run on killswitch activation."""
        self._on_activate_callbacks.append(callback)

    async def activate(
        self,
        reason: str,
        scope: ShutdownScope = ShutdownScope.SYSTEM,
        trigger: str = "manual",
    ) -> KillswitchEvent:
        """Activate the killswitch. Not reversible for the current run."""
        if self._active:
            return self._event

        self._active = True
        self._activation_reason = reason
        self._activation_time = time.time()
        self._event = KillswitchEvent(
            reason=reason, scope=scope, trigger=trigger,
        )

        import logging
        logger = logging.getLogger("killswitch")
        logger.critical("KILLSWITCH ACTIVATED: %s", reason)

        # Phase 1: Cancel agent tasks
        for name, task in self._agents.items():
            if not task.done():
                task.cancel(msg=f"KILLSWITCH: {reason}")

        # Phase 2-3: Run cleanup callbacks
        for callback in self._on_activate_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await asyncio.wait_for(callback(self._event), timeout=5.0)
                else:
                    callback(self._event)
            except Exception:
                pass  # Callbacks must not prevent shutdown

        # Write post-mortem
        self._write_postmortem()

        return self._event

    def check(self) -> None:
        """Check if the killswitch is active and raise if so.

        Call this before each significant operation (LLM calls, tool
        executions, workflow steps).

        Raises:
            KillswitchActivatedError: If the killswitch is active.
        """
        if self._active:
            raise KillswitchActivatedError(self._activation_reason)

        # Check signal file
        if os.path.exists(self.signal_file):
            self._active = True
            self._activation_reason = f"Signal file detected: {self.signal_file}"
            raise KillswitchActivatedError(self._activation_reason)

        # Check environment variable
        if os.getenv("KILLSWITCH_ACTIVE", "").lower() in ("true", "1", "yes"):
            self._active = True
            self._activation_reason = "Environment variable KILLSWITCH_ACTIVE is set"
            raise KillswitchActivatedError(self._activation_reason)

    def deactivate(self) -> None:
        """Deactivate the killswitch. Only call after root cause is resolved."""
        import logging
        logger = logging.getLogger("killswitch")
        logger.warning(
            "Killswitch deactivated. Previous reason: %s",
            self._activation_reason,
        )
        self._active = False
        self._activation_reason = ""

        if os.path.exists(self.signal_file):
            os.remove(self.signal_file)

    def install_signal_handler(self) -> None:
        """Install SIGUSR1 as a killswitch trigger."""
        def _handler(signum, frame):
            asyncio.get_event_loop().create_task(
                self.activate(
                    reason="Signal SIGUSR1 received",
                    trigger="signal",
                )
            )
        signal.signal(signal.SIGUSR1, _handler)

    def _write_postmortem(self) -> None:
        """Write killswitch context to disk for post-incident review."""
        if self._event is None:
            return
        postmortem = {
            "killswitch_event": {
                "timestamp": self._event.timestamp,
                "reason": self._event.reason,
                "scope": self._event.scope.value,
                "trigger": self._event.trigger,
            },
            "agents_cancelled": list(self._agents.keys()),
        }
        try:
            path = Path("/tmp/killswitch_postmortem.json")
            path.write_text(json.dumps(postmortem, indent=2, default=str))
        except Exception:
            pass  # Best-effort write
```

## State Preservation

### What Is Preserved

| Data | Location | Purpose |
|---|---|---|
| Workflow steps (completed + in-progress) | Post-mortem JSON | Resume from last successful step |
| Agent conversation histories | Post-mortem JSON | Restore agent context |
| SharedState contents | Post-mortem JSON | Restore cross-agent state |
| Budget counters (tokens, cost) | Post-mortem JSON | Continue budget tracking |
| Activation reason and timestamp | Post-mortem JSON + logs | Root cause analysis |

### What Is NOT Preserved

| Data | Reason |
|---|---|
| In-flight LLM responses | Cancelled during Phase 1 |
| Running subprocess outputs | Terminated during Phase 1 |
| Temporary files | Not tracked centrally |
| Network connections | Closed during shutdown |

## Usage in Workflows

```python
killswitch = Killswitch()
killswitch.install_signal_handler()

# Register cleanup callbacks
killswitch.register_callback(flush_logs)
killswitch.register_callback(save_checkpoint)
killswitch.register_callback(notify_operators)

# Guard agent execution
async def run_agent_safely(agent, task):
    agent_task = asyncio.create_task(agent.run(task))
    killswitch.register_agent(agent.config.name, agent_task)

    try:
        return await agent_task
    except asyncio.CancelledError:
        if killswitch.is_active:
            logger.critical("Agent killed by killswitch", agent=agent.config.name)
            raise
        raise

# Check killswitch before expensive operations
async def call_llm(prompt: str) -> str:
    killswitch.check()  # Raises KillswitchActivatedError if active
    return await llm.generate(prompt)
```

## Recovery Process

### Step 1: Investigate

Read the post-mortem and logs to understand why the killswitch activated:

```bash
# View the post-mortem
cat /tmp/killswitch_postmortem.json | python -m json.tool

# Check application logs
grep "KILLSWITCH" /var/log/agent-app.log
```

### Step 2: Resolve the Root Cause

| Reason | Resolution |
|---|---|
| Budget exceeded | Increase budget limits or reduce agent scope |
| Leaked secrets in output | Identify the source, revoke compromised credentials, strengthen output validation |
| Cascade failure | Fix the underlying issue causing agent failures |
| Escalation timeout | Review escalation channel configuration |
| Runaway loop | Fix agent logic, reduce `max_rounds` |
| Resource exhaustion | Scale infrastructure or optimize resource usage |

### Step 3: Clear the Killswitch

```bash
# Remove the signal file
rm -f /tmp/agentic_killswitch

# Unset the environment variable
unset KILLSWITCH_ACTIVE
```

Or programmatically:

```python
killswitch.deactivate()
```

### Step 4: Resume or Restart

- **Resume from snapshot**: Load the post-mortem and continue from the last successful step (requires checkpoint support in your workflow).
- **Full restart**: Reset budgets, clear agent histories, and re-run the workflow from the beginning.

The killswitch is **not reversible** within a run. To resume work, start a new run after addressing the root cause.

### Step 5: Post-Incident Review

Document what happened:

1. What triggered the killswitch?
2. How long was the system down?
3. What data or work was lost?
4. What was the root cause?
5. What changes prevent recurrence?

## Pre-flight Checklist

Before deploying any agent workflow to production, verify:

- [ ] Killswitch is initialized before any agents start
- [ ] All agent tasks are registered with the killswitch
- [ ] Signal handler is installed (`install_signal_handler()`)
- [ ] Log flush callback is registered
- [ ] Notification callback is registered
- [ ] Budget limiter is configured with hard limits (2x soft limit for killswitch trigger)
- [ ] Post-mortem output path is writable

## Monitoring

Track killswitch events with the metrics collector:

| Metric | Type | Alert Condition |
|---|---|---|
| `killswitch.activations` | Counter | Any increment |
| `killswitch.active_duration_seconds` | Gauge | Greater than 0 |
| `killswitch.recovery_time_seconds` | Histogram | p95 above 600 seconds |

## Related Documents

- [THROTTLE.md](THROTTLE.md) -- Rate limiting (first line of defense).
- [ESCALATE.md](ESCALATE.md) -- Human-in-the-loop (second line of defense).
- `guardrails/budget_limiter.py` -- Budget enforcement that can trigger killswitch.
- `guardrails/input_validator.py` -- Input validation that can trigger killswitch.
