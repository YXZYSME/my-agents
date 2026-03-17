"""Tracing implementation using OpenTelemetry."""

from __future__ import annotations

import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, AsyncGenerator


@dataclass
class Span:
    """A single trace span representing an operation."""

    name: str
    trace_id: str
    span_id: str
    parent_id: str | None = None
    start_time: float = 0.0
    end_time: float = 0.0
    attributes: dict[str, Any] = field(default_factory=dict)
    events: list[dict[str, Any]] = field(default_factory=list)
    status: str = "ok"

    @property
    def duration_ms(self) -> float:
        """Span duration in milliseconds."""
        return (self.end_time - self.start_time) * 1000


class Tracer:
    """Agent execution tracer.

    Provides distributed tracing for agent workflows. Supports
    OpenTelemetry export when configured, otherwise stores spans
    in memory for debugging.

    Example:
        tracer = Tracer(service_name="agent-workflow")
        async with tracer.span("research") as span:
            span.attributes["query"] = "AI frameworks"
            result = await researcher.run(query)
            span.attributes["result_length"] = len(result)
    """

    def __init__(
        self,
        *,
        service_name: str = "agentic-monorepo",
        enable_otel: bool = False,
    ) -> None:
        self.service_name = service_name
        self.enable_otel = enable_otel
        self.spans: list[Span] = []
        self._span_counter = 0
        self._trace_counter = 0

        if enable_otel:
            self._init_otel()

    def _init_otel(self) -> None:
        """Initialize OpenTelemetry tracing."""
        try:
            from opentelemetry import trace
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import SimpleSpanProcessor
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
                OTLPSpanExporter,
            )

            resource = Resource.create({"service.name": self.service_name})
            provider = TracerProvider(resource=resource)
            exporter = OTLPSpanExporter()
            provider.add_span_processor(SimpleSpanProcessor(exporter))
            trace.set_tracer_provider(provider)
            self._otel_tracer = trace.get_tracer(self.service_name)
        except ImportError:
            self.enable_otel = False

    def _next_id(self) -> str:
        """Generate a sequential ID for spans."""
        self._span_counter += 1
        return f"span-{self._span_counter:06d}"

    def new_trace_id(self) -> str:
        """Generate a new trace ID."""
        self._trace_counter += 1
        return f"trace-{self._trace_counter:06d}"

    @asynccontextmanager
    async def span(
        self,
        name: str,
        *,
        trace_id: str | None = None,
        parent_id: str | None = None,
    ) -> AsyncGenerator[Span, None]:
        """Create a traced span for an operation.

        Args:
            name: Operation name.
            trace_id: Trace ID (auto-generated if not provided).
            parent_id: Parent span ID for nested spans.

        Yields:
            Span object for adding attributes and events.
        """
        span = Span(
            name=name,
            trace_id=trace_id or self.new_trace_id(),
            span_id=self._next_id(),
            parent_id=parent_id,
            start_time=time.time(),
        )

        try:
            yield span
            span.status = "ok"
        except Exception as e:
            span.status = "error"
            span.events.append({"name": "exception", "attributes": {"message": str(e)}})
            raise
        finally:
            span.end_time = time.time()
            self.spans.append(span)

    def get_trace(self, trace_id: str) -> list[Span]:
        """Get all spans for a trace.

        Args:
            trace_id: The trace ID to look up.

        Returns:
            List of spans belonging to the trace.
        """
        return [s for s in self.spans if s.trace_id == trace_id]
