"""Accuracy evaluator — measures response correctness."""

from __future__ import annotations

import re
from typing import Any

from evals.base import BaseEvaluator, EvalResult


class AccuracyEvaluator(BaseEvaluator):
    """Evaluate response accuracy against expected outputs.

    Supports multiple comparison strategies:
    - exact: Exact string match
    - contains: Expected string is contained in output
    - regex: Expected pattern matches output
    - semantic: Keyword overlap scoring
    """

    def __init__(self, *, strategy: str = "semantic", threshold: float = 0.7) -> None:
        self.strategy = strategy
        self.threshold = threshold

    @property
    def name(self) -> str:
        return f"accuracy_{self.strategy}"

    async def evaluate(
        self,
        output: str,
        *,
        expected: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> EvalResult:
        """Evaluate output accuracy against expected result.

        Args:
            output: The agent's output.
            expected: The expected/reference output.
            context: Optional context with 'keywords' list for semantic matching.

        Returns:
            EvalResult with accuracy score.
        """
        if expected is None and (context is None or "keywords" not in context):
            return EvalResult(
                name=self.name, score=0.0, passed=False, details={"error": "No expected output"}
            )

        if self.strategy == "exact":
            score = 1.0 if output.strip() == (expected or "").strip() else 0.0
        elif self.strategy == "contains":
            score = 1.0 if (expected or "") in output else 0.0
        elif self.strategy == "regex":
            score = 1.0 if re.search(expected or "", output) else 0.0
        elif self.strategy == "semantic":
            score = self._keyword_overlap(output, expected, context)
        else:
            score = 0.0

        return EvalResult(
            name=self.name,
            score=score,
            passed=score >= self.threshold,
            details={"strategy": self.strategy, "threshold": self.threshold},
        )

    def _keyword_overlap(
        self,
        output: str,
        expected: str | None,
        context: dict[str, Any] | None,
    ) -> float:
        """Score based on keyword overlap between output and expected.

        Args:
            output: The agent's output.
            expected: Expected output text.
            context: Optional context with explicit keywords.

        Returns:
            Overlap score between 0.0 and 1.0.
        """
        output_words = set(output.lower().split())

        if context and "keywords" in context:
            keywords = set(k.lower() for k in context["keywords"])
        elif expected:
            keywords = set(expected.lower().split())
        else:
            return 0.0

        if not keywords:
            return 0.0

        overlap = keywords & output_words
        return len(overlap) / len(keywords)
