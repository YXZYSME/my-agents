"""Short-term memory — in-process conversation buffer."""

from __future__ import annotations

import time
from collections import OrderedDict
from typing import Any

from memory.base import BaseMemory, MemoryEntry


class ShortTermMemory(BaseMemory):
    """In-memory conversation buffer with optional size limits.

    Stores recent interactions in an ordered dictionary with LRU eviction.
    Suitable for maintaining context within a single session.

    Example:
        memory = ShortTermMemory(max_entries=100)
        await memory.set("user_query", "What is LangGraph?")
        await memory.set("agent_response", "LangGraph is a framework for...")
        result = await memory.get("user_query")
    """

    def __init__(self, *, max_entries: int = 1000) -> None:
        self.max_entries = max_entries
        self._store: OrderedDict[str, MemoryEntry] = OrderedDict()

    async def get(self, key: str) -> Any | None:
        """Retrieve a value, moving it to the end (most recent).

        Args:
            key: The memory key.

        Returns:
            The stored value, or None if not found.
        """
        if key in self._store:
            self._store.move_to_end(key)
            return self._store[key].value
        return None

    async def set(self, key: str, value: Any, **metadata: Any) -> None:
        """Store a value, evicting oldest entries if at capacity.

        Args:
            key: The memory key.
            value: The value to store.
            **metadata: Additional metadata to attach.
        """
        entry = MemoryEntry(
            key=key,
            value=value,
            metadata=metadata,
            timestamp=time.time(),
        )

        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = entry

        # Evict oldest entries if over capacity
        while len(self._store) > self.max_entries:
            self._store.popitem(last=False)

    async def delete(self, key: str) -> bool:
        """Delete an entry from memory.

        Args:
            key: The memory key.

        Returns:
            True if found and deleted.
        """
        if key in self._store:
            del self._store[key]
            return True
        return False

    async def search(self, query: str, *, top_k: int = 5) -> list[MemoryEntry]:
        """Search by substring match on keys and string values.

        Args:
            query: Search string.
            top_k: Maximum results.

        Returns:
            Matching entries, most recent first.
        """
        query_lower = query.lower()
        matches: list[MemoryEntry] = []

        for entry in reversed(self._store.values()):
            if query_lower in entry.key.lower():
                matches.append(entry)
            elif isinstance(entry.value, str) and query_lower in entry.value.lower():
                matches.append(entry)

            if len(matches) >= top_k:
                break

        return matches

    async def clear(self) -> None:
        """Clear all entries."""
        self._store.clear()

    def __len__(self) -> int:
        return len(self._store)
