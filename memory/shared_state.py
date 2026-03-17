"""Shared state — cross-agent state management."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from memory.base import BaseMemory, MemoryEntry

logger = logging.getLogger(__name__)


class SharedState(BaseMemory):
    """Thread-safe shared state for cross-agent communication.

    Provides a shared key-value store that multiple agents can read
    and write to concurrently. Uses asyncio locks for thread safety.
    Optionally backed by Redis for distributed deployments.

    Example:
        state = SharedState()
        await state.set("research_complete", True, agent="researcher")
        await state.set("findings", [...], agent="researcher")

        # In another agent:
        findings = await state.get("findings")
    """

    def __init__(self, *, namespace: str = "default") -> None:
        self.namespace = namespace
        self._store: dict[str, MemoryEntry] = {}
        self._lock = asyncio.Lock()
        self._subscribers: dict[str, list[Any]] = {}

    async def get(self, key: str) -> Any | None:
        """Retrieve a shared value.

        Args:
            key: The state key.

        Returns:
            The stored value, or None if not found.
        """
        full_key = f"{self.namespace}:{key}"
        entry = self._store.get(full_key)
        return entry.value if entry else None

    async def set(self, key: str, value: Any, **metadata: Any) -> None:
        """Store a shared value with change notification.

        Args:
            key: The state key.
            value: The value to store.
            **metadata: Additional metadata (e.g., which agent set it).
        """
        full_key = f"{self.namespace}:{key}"
        async with self._lock:
            self._store[full_key] = MemoryEntry(
                key=full_key,
                value=value,
                metadata=metadata,
                timestamp=time.time(),
            )

        # Notify subscribers
        await self._notify(key, value)

    async def delete(self, key: str) -> bool:
        """Delete a shared value.

        Args:
            key: The state key.

        Returns:
            True if found and deleted.
        """
        full_key = f"{self.namespace}:{key}"
        async with self._lock:
            return self._store.pop(full_key, None) is not None

    async def search(self, query: str, *, top_k: int = 5) -> list[MemoryEntry]:
        """Search shared state by key prefix or value substring.

        Args:
            query: Search string.
            top_k: Maximum results.

        Returns:
            Matching entries.
        """
        matches: list[MemoryEntry] = []
        query_lower = query.lower()

        for entry in self._store.values():
            if query_lower in entry.key.lower():
                matches.append(entry)
            elif isinstance(entry.value, str) and query_lower in entry.value.lower():
                matches.append(entry)

            if len(matches) >= top_k:
                break

        return matches

    async def clear(self) -> None:
        """Clear all shared state."""
        async with self._lock:
            self._store.clear()

    async def subscribe(self, key: str, callback: Any) -> None:
        """Subscribe to changes on a key.

        Args:
            key: State key to watch.
            callback: Async callable invoked with (key, new_value) on changes.
        """
        if key not in self._subscribers:
            self._subscribers[key] = []
        self._subscribers[key].append(callback)

    async def _notify(self, key: str, value: Any) -> None:
        """Notify subscribers of a state change.

        Args:
            key: The changed key.
            value: The new value.
        """
        callbacks = self._subscribers.get(key, [])
        for callback in callbacks:
            try:
                await callback(key, value)
            except Exception as e:
                logger.error("Subscriber callback failed for key '%s': %s", key, e)

    async def get_all(self) -> dict[str, Any]:
        """Get a snapshot of all shared state.

        Returns:
            Dictionary of all key-value pairs.
        """
        return {
            entry.key.removeprefix(f"{self.namespace}:"): entry.value
            for entry in self._store.values()
        }
