"""Custom metrics collector for agent monitoring."""

from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MetricPoint:
    """A single metric data point."""

    name: str
    value: float
    timestamp: float
    tags: dict[str, str] = field(default_factory=dict)


class MetricsCollector:
    """Collect and aggregate custom metrics for agent operations.

    Tracks counters, gauges, and histograms for monitoring agent
    performance, cost, and reliability.

    Example:
        metrics = MetricsCollector()
        metrics.increment("agent.requests", tags={"agent": "researcher"})
        metrics.gauge("agent.tokens_used", 1500, tags={"model": "gpt-4o"})
        metrics.histogram("agent.latency_ms", 250.5)
    """

    def __init__(self) -> None:
        self._counters: dict[str, float] = defaultdict(float)
        self._gauges: dict[str, float] = {}
        self._histograms: dict[str, list[float]] = defaultdict(list)
        self._points: list[MetricPoint] = []

    def increment(
        self, name: str, value: float = 1.0, *, tags: dict[str, str] | None = None
    ) -> None:
        """Increment a counter metric.

        Args:
            name: Metric name (e.g., "agent.requests").
            value: Amount to increment by.
            tags: Optional key-value tags.
        """
        key = self._make_key(name, tags)
        self._counters[key] += value
        self._record(name, self._counters[key], tags)

    def gauge(
        self, name: str, value: float, *, tags: dict[str, str] | None = None
    ) -> None:
        """Set a gauge metric to a specific value.

        Args:
            name: Metric name (e.g., "agent.tokens_used").
            value: Current value.
            tags: Optional key-value tags.
        """
        key = self._make_key(name, tags)
        self._gauges[key] = value
        self._record(name, value, tags)

    def histogram(
        self, name: str, value: float, *, tags: dict[str, str] | None = None
    ) -> None:
        """Record a histogram metric value.

        Args:
            name: Metric name (e.g., "agent.latency_ms").
            value: Observed value.
            tags: Optional key-value tags.
        """
        key = self._make_key(name, tags)
        self._histograms[key].append(value)
        self._record(name, value, tags)

    def get_counter(self, name: str, *, tags: dict[str, str] | None = None) -> float:
        """Get the current counter value.

        Args:
            name: Metric name.
            tags: Optional tags to filter by.

        Returns:
            Current counter value.
        """
        return self._counters.get(self._make_key(name, tags), 0.0)

    def get_histogram_stats(
        self, name: str, *, tags: dict[str, str] | None = None
    ) -> dict[str, float]:
        """Get histogram statistics.

        Args:
            name: Metric name.
            tags: Optional tags to filter by.

        Returns:
            Dict with count, min, max, avg, p50, p95, p99 values.
        """
        values = self._histograms.get(self._make_key(name, tags), [])
        if not values:
            return {"count": 0}

        sorted_vals = sorted(values)
        n = len(sorted_vals)
        return {
            "count": n,
            "min": sorted_vals[0],
            "max": sorted_vals[-1],
            "avg": sum(sorted_vals) / n,
            "p50": sorted_vals[int(n * 0.5)],
            "p95": sorted_vals[int(n * 0.95)],
            "p99": sorted_vals[min(int(n * 0.99), n - 1)],
        }

    def reset(self) -> None:
        """Reset all metrics."""
        self._counters.clear()
        self._gauges.clear()
        self._histograms.clear()
        self._points.clear()

    def _record(self, name: str, value: float, tags: dict[str, str] | None) -> None:
        """Record a metric data point."""
        self._points.append(
            MetricPoint(name=name, value=value, timestamp=time.time(), tags=tags or {})
        )

    @staticmethod
    def _make_key(name: str, tags: dict[str, str] | None) -> str:
        """Create a unique key from metric name and tags."""
        if not tags:
            return name
        tag_str = ",".join(f"{k}={v}" for k, v in sorted(tags.items()))
        return f"{name}[{tag_str}]"
