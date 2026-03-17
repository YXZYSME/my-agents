"""Base memory interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field


class MemoryEntry(BaseModel):
    """A single entry in memory."""

    key: str
    value: Any
    metadata: dict[str, Any] = Field(default_factory=dict)
    timestamp: float = 0.0


class BaseMemory(ABC):
    """Abstract base class for memory implementations.

    Memory provides state persistence across agent interactions.
    Implementations handle different scopes (short-term, long-term, shared).
    """

    @abstractmethod
    async def get(self, key: str) -> Any | None:
        """Retrieve a value from memory.

        Args:
            key: The memory key to look up.

        Returns:
            The stored value, or None if not found.
        """
        ...

    @abstractmethod
    async def set(self, key: str, value: Any, **metadata: Any) -> None:
        """Store a value in memory.

        Args:
            key: The memory key.
            value: The value to store.
            **metadata: Additional metadata to attach.
        """
        ...

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """Delete a value from memory.

        Args:
            key: The memory key to delete.

        Returns:
            True if the key was found and deleted, False otherwise.
        """
        ...

    @abstractmethod
    async def search(self, query: str, *, top_k: int = 5) -> list[MemoryEntry]:
        """Search memory by semantic similarity or keyword.

        Args:
            query: Search query string.
            top_k: Maximum number of results to return.

        Returns:
            List of matching MemoryEntry objects.
        """
        ...

    @abstractmethod
    async def clear(self) -> None:
        """Clear all entries from memory."""
        ...
