"""Base evaluator abstract class."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class EvalResult(BaseModel):
    """Result from an evaluation run."""

    name: str
    score: float  # 0.0 to 1.0
    passed: bool
    details: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvalSuite(BaseModel):
    """Collection of evaluation results."""

    results: list[EvalResult] = Field(default_factory=list)

    @property
    def overall_score(self) -> float:
        """Average score across all evaluations."""
        if not self.results:
            return 0.0
        return sum(r.score for r in self.results) / len(self.results)

    @property
    def pass_rate(self) -> float:
        """Percentage of evaluations that passed."""
        if not self.results:
            return 0.0
        return sum(1 for r in self.results if r.passed) / len(self.results)


class BaseEvaluator(ABC):
    """Abstract base class for evaluation implementations.

    Evaluators assess agent outputs against expected criteria.
    Subclasses implement specific evaluation strategies.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Evaluator name."""
        ...

    @abstractmethod
    async def evaluate(
        self,
        output: str,
        *,
        expected: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> EvalResult:
        """Evaluate an agent output.

        Args:
            output: The agent's output to evaluate.
            expected: Optional expected/reference output.
            context: Optional additional context for evaluation.

        Returns:
            EvalResult with score and pass/fail.
        """
        ...
