"""Token and cost budget management."""

from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class BudgetStatus:
    """Current budget utilization status."""

    tokens_used: int
    tokens_remaining: int
    cost_used: float
    cost_remaining: float
    is_within_budget: bool


class BudgetExceededError(Exception):
    """Raised when a budget limit is exceeded."""


class BudgetLimiter:
    """Track and enforce token and cost budgets.

    Prevents runaway agent executions by tracking cumulative
    token usage and estimated costs, with configurable limits.

    Example:
        budget = BudgetLimiter(max_tokens=100_000, max_cost_usd=5.00)

        # Before each LLM call:
        budget.check_budget()  # Raises BudgetExceededError if over limit

        # After each LLM call:
        budget.record_usage(
            input_tokens=500,
            output_tokens=200,
            model="gpt-4o",
        )
    """

    # Approximate cost per 1M tokens (input/output) by model
    MODEL_PRICING: dict[str, tuple[float, float]] = {
        "gpt-4o": (2.50, 10.00),
        "gpt-4o-mini": (0.15, 0.60),
        "gpt-4-turbo": (10.00, 30.00),
        "claude-sonnet-4-20250514": (3.00, 15.00),
        "claude-opus-4-20250514": (15.00, 75.00),
        "claude-haiku-3-5": (0.80, 4.00),
    }

    def __init__(
        self,
        *,
        max_tokens: int = 100_000,
        max_cost_usd: float = 5.00,
    ) -> None:
        self.max_tokens = max_tokens
        self.max_cost_usd = max_cost_usd
        self._total_tokens = 0
        self._total_cost = 0.0
        self._call_count = 0

    def record_usage(
        self,
        *,
        input_tokens: int,
        output_tokens: int,
        model: str = "gpt-4o",
    ) -> BudgetStatus:
        """Record token usage from an LLM call.

        Args:
            input_tokens: Number of input tokens.
            output_tokens: Number of output tokens.
            model: Model name for cost estimation.

        Returns:
            Current BudgetStatus after recording.
        """
        total = input_tokens + output_tokens
        self._total_tokens += total
        self._call_count += 1

        # Estimate cost
        input_rate, output_rate = self.MODEL_PRICING.get(model, (5.0, 15.0))
        cost = (input_tokens / 1_000_000 * input_rate) + (
            output_tokens / 1_000_000 * output_rate
        )
        self._total_cost += cost

        logger.debug(
            "Budget: +%d tokens ($%.4f), total: %d tokens ($%.4f)",
            total, cost, self._total_tokens, self._total_cost,
        )

        return self.status

    def check_budget(self) -> BudgetStatus:
        """Check if current usage is within budget limits.

        Returns:
            Current BudgetStatus.

        Raises:
            BudgetExceededError: If either token or cost limit is exceeded.
        """
        status = self.status

        if self._total_tokens >= self.max_tokens:
            msg = (
                f"Token budget exceeded: {self._total_tokens:,} / {self.max_tokens:,} tokens"
            )
            raise BudgetExceededError(msg)

        if self._total_cost >= self.max_cost_usd:
            msg = f"Cost budget exceeded: ${self._total_cost:.4f} / ${self.max_cost_usd:.2f}"
            raise BudgetExceededError(msg)

        return status

    @property
    def status(self) -> BudgetStatus:
        """Get current budget status."""
        return BudgetStatus(
            tokens_used=self._total_tokens,
            tokens_remaining=max(0, self.max_tokens - self._total_tokens),
            cost_used=self._total_cost,
            cost_remaining=max(0.0, self.max_cost_usd - self._total_cost),
            is_within_budget=(
                self._total_tokens < self.max_tokens
                and self._total_cost < self.max_cost_usd
            ),
        )

    def reset(self) -> None:
        """Reset all budget counters."""
        self._total_tokens = 0
        self._total_cost = 0.0
        self._call_count = 0
