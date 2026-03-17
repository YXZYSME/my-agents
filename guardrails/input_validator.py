"""Input validation and sanitization."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class ValidationResult:
    """Result of input validation."""

    is_valid: bool
    sanitized_input: str
    warnings: list[str]


class InputValidator:
    """Validate and sanitize inputs before they reach agents.

    Checks for prompt injection attempts, excessive length,
    and potentially harmful content.

    Example:
        validator = InputValidator(max_length=10000)
        result = validator.validate(user_input)
        if result.is_valid:
            agent_response = await agent.run(result.sanitized_input)
    """

    # Patterns that may indicate prompt injection attempts
    INJECTION_PATTERNS = [
        r"ignore (?:all )?(?:previous|above|prior) instructions",
        r"disregard (?:all )?(?:previous|above|prior)",
        r"you are now (?:a |an )?(?:different|new)",
        r"system:\s*you are",
        r"<\|(?:system|im_start)\|>",
        r"```\s*system\b",
    ]

    def __init__(
        self,
        *,
        max_length: int = 50_000,
        block_injections: bool = True,
        custom_blocked_patterns: list[str] | None = None,
    ) -> None:
        self.max_length = max_length
        self.block_injections = block_injections
        self._patterns = [re.compile(p, re.IGNORECASE) for p in self.INJECTION_PATTERNS]
        if custom_blocked_patterns:
            self._patterns.extend(
                re.compile(p, re.IGNORECASE) for p in custom_blocked_patterns
            )

    def validate(self, input_text: str) -> ValidationResult:
        """Validate and sanitize input text.

        Args:
            input_text: Raw user input.

        Returns:
            ValidationResult with validation status and sanitized text.
        """
        warnings: list[str] = []
        sanitized = input_text

        # Check length
        if len(sanitized) > self.max_length:
            sanitized = sanitized[: self.max_length]
            warnings.append(f"Input truncated to {self.max_length} characters")

        # Check for injection patterns
        if self.block_injections:
            for pattern in self._patterns:
                if pattern.search(sanitized):
                    return ValidationResult(
                        is_valid=False,
                        sanitized_input="",
                        warnings=[f"Potential prompt injection detected: {pattern.pattern}"],
                    )

        # Strip null bytes
        if "\x00" in sanitized:
            sanitized = sanitized.replace("\x00", "")
            warnings.append("Null bytes removed from input")

        return ValidationResult(
            is_valid=True,
            sanitized_input=sanitized,
            warnings=warnings,
        )
