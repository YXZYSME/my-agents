"""Latency evaluator — measures agent performance timing."""

from __future__ import annotations

import time
from typing import Any, Callable, Coroutine

from evals.base import BaseEvaluator, EvalResult


class LatencyEvaluator(BaseEvaluator):
    """Evaluate agent response latency.

    Measures the time taken for an agent to produce a response
    and compares against configurable thresholds.
    """

    def __init__(
        self,
        *,
        max_latency_seconds: float = 10.0,
        target_latency_seconds: float = 3.0,
    ) -> None:
        self.max_latency = max_latency_seconds
        self.target_latency = target_latency_seconds

    @property
    def name(self) -> str:
        return "latency"

    async def evaluate(
        self,
        output: str,
        *,
        expected: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> EvalResult:
        """Evaluate based on pre-recorded latency from context.

        Args:
            output: The agent's output (unused for latency eval).
            expected: Not used.
            context: Must include 'latency_seconds' key.

        Returns:
            EvalResult with latency score.
        """
        if context is None or "latency_seconds" not in context:
            return EvalResult(
                name=self.name,
                score=0.0,
                passed=False,
                details={"error": "No latency_seconds in context"},
            )

        latency = context["latency_seconds"]
        passed = latency <= self.max_latency

        # Score: 1.0 at or below target, linear decay to 0.0 at max
        if latency <= self.target_latency:
            score = 1.0
        elif latency >= self.max_latency:
            score = 0.0
        else:
            score = 1.0 - (latency - self.target_latency) / (
                self.max_latency - self.target_latency
            )

        return EvalResult(
            name=self.name,
            score=score,
            passed=passed,
            details={
                "latency_seconds": latency,
                "target_seconds": self.target_latency,
                "max_seconds": self.max_latency,
            },
        )

    async def benchmark(
        self,
        func: Callable[..., Coroutine[Any, Any, str]],
        *args: Any,
        iterations: int = 5,
        **kwargs: Any,
    ) -> EvalResult:
        """Benchmark an async function's latency.

        Args:
            func: Async function to benchmark.
            *args: Positional arguments for the function.
            iterations: Number of iterations to average.
            **kwargs: Keyword arguments for the function.

        Returns:
            EvalResult with average latency metrics.
        """
        latencies: list[float] = []

        for _ in range(iterations):
            start = time.perf_counter()
            await func(*args, **kwargs)
            elapsed = time.perf_counter() - start
            latencies.append(elapsed)

        avg_latency = sum(latencies) / len(latencies)
        min_latency = min(latencies)
        max_latency = max(latencies)
        p95_latency = sorted(latencies)[int(0.95 * len(latencies))]

        return await self.evaluate(
            "",
            context={
                "latency_seconds": avg_latency,
                "min_seconds": min_latency,
                "max_seconds": max_latency,
                "p95_seconds": p95_latency,
                "iterations": iterations,
            },
        )
