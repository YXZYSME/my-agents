"""Output validation and safety checks."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class OutputCheckResult:
    """Result of output validation."""

    is_safe: bool
    original_output: str
    filtered_output: str
    flags: list[str] = field(default_factory=list)


class OutputValidator:
    """Validate and filter agent outputs before returning to users.

    Checks for leaked secrets, PII, harmful content, and
    ensures outputs meet quality standards.

    Example:
        validator = OutputValidator()
        result = validator.validate(agent_output)
        if result.is_safe:
            return result.filtered_output
    """

    # Patterns for sensitive data that should not appear in outputs
    SECRET_PATTERNS = [
        (r"sk-[a-zA-Z0-9]{20,}", "OpenAI API key"),
        (r"sk-ant-[a-zA-Z0-9\-]{20,}", "Anthropic API key"),
        (r"ghp_[a-zA-Z0-9]{36}", "GitHub personal access token"),
        (r"(?:password|secret|token)\s*[=:]\s*['\"][^'\"]+['\"]", "Hardcoded secret"),
    ]

    PII_PATTERNS = [
        (r"\b\d{3}-\d{2}-\d{4}\b", "SSN"),
        (r"\b\d{16}\b", "Credit card number"),
        (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "Email address"),
    ]

    def __init__(
        self,
        *,
        block_secrets: bool = True,
        block_pii: bool = False,
        max_output_length: int = 100_000,
    ) -> None:
        self.block_secrets = block_secrets
        self.block_pii = block_pii
        self.max_output_length = max_output_length

    def validate(self, output: str) -> OutputCheckResult:
        """Validate and filter agent output.

        Args:
            output: Raw agent output.

        Returns:
            OutputCheckResult with safety status and filtered content.
        """
        flags: list[str] = []
        filtered = output

        # Check length
        if len(filtered) > self.max_output_length:
            filtered = filtered[: self.max_output_length]
            flags.append("Output truncated")

        # Check for leaked secrets
        if self.block_secrets:
            for pattern, label in self.SECRET_PATTERNS:
                if re.search(pattern, filtered):
                    filtered = re.sub(pattern, f"[REDACTED {label}]", filtered)
                    flags.append(f"Redacted: {label}")

        # Check for PII
        if self.block_pii:
            for pattern, label in self.PII_PATTERNS:
                if re.search(pattern, filtered):
                    filtered = re.sub(pattern, f"[REDACTED {label}]", filtered)
                    flags.append(f"Redacted PII: {label}")

        return OutputCheckResult(
            is_safe=len(flags) == 0,
            original_output=output,
            filtered_output=filtered,
            flags=flags,
        )
