"""Unit tests for the memory module (base, short_term, shared_state)."""

from __future__ import annotations

import pytest

from memory.base import BaseMemory, MemoryEntry
from memory.shared_state import SharedState
from memory.short_term import ShortTermMemory


# ---------------------------------------------------------------------------
# BaseMemory — abstract contract
# ---------------------------------------------------------------------------


class TestBaseMemoryAbstract:
    def test_cannot_instantiate_base_memory(self) -> None:
        with pytest.raises(TypeError):
            BaseMemory()  # type: ignore[abstract]


# ---------------------------------------------------------------------------
# ShortTermMemory — get / set / delete
# ---------------------------------------------------------------------------


class TestShortTermMemoryBasics:
    async def test_set_and_get(self, short_term_memory: ShortTermMemory) -> None:
        await short_term_memory.set("key1", "value1")
        result = await short_term_memory.get("key1")
        assert result == "value1"

    async def test_get_missing_key_returns_none(
        self, short_term_memory: ShortTermMemory
    ) -> None:
        result = await short_term_memory.get("nonexistent")
        assert result is None

    async def test_overwrite_existing_key(
        self, short_term_memory: ShortTermMemory
    ) -> None:
        await short_term_memory.set("k", "old")
        await short_term_memory.set("k", "new")
        assert await short_term_memory.get("k") == "new"

    async def test_delete_existing_key(
        self, short_term_memory: ShortTermMemory
    ) -> None:
        await short_term_memory.set("del_me", 42)
        deleted = await short_term_memory.delete("del_me")
        assert deleted is True
        assert await short_term_memory.get("del_me") is None

    async def test_delete_missing_key_returns_false(
        self, short_term_memory: ShortTermMemory
    ) -> None:
        deleted = await short_term_memory.delete("nope")
        assert deleted is False

    async def test_clear(self, short_term_memory: ShortTermMemory) -> None:
        await short_term_memory.set("a", 1)
        await short_term_memory.set("b", 2)
        assert len(short_term_memory) == 2
        await short_term_memory.clear()
        assert len(short_term_memory) == 0

    async def test_len(self, short_term_memory: ShortTermMemory) -> None:
        assert len(short_term_memory) == 0
        await short_term_memory.set("x", "y")
        assert len(short_term_memory) == 1

    async def test_set_with_metadata(self, short_term_memory: ShortTermMemory) -> None:
        await short_term_memory.set("m", "val", source="test", priority=1)
        entry = short_term_memory._store["m"]
        assert entry.metadata["source"] == "test"
        assert entry.metadata["priority"] == 1


# ---------------------------------------------------------------------------
# ShortTermMemory — LRU eviction
# ---------------------------------------------------------------------------


class TestShortTermMemoryEviction:
    async def test_evicts_oldest_when_over_capacity(self) -> None:
        mem = ShortTermMemory(max_entries=3)
        await mem.set("a", 1)
        await mem.set("b", 2)
        await mem.set("c", 3)
        # At capacity — adding one more should evict "a"
        await mem.set("d", 4)

        assert len(mem) == 3
        assert await mem.get("a") is None  # evicted
        assert await mem.get("b") == 2
        assert await mem.get("c") == 3
        assert await mem.get("d") == 4

    async def test_accessing_key_refreshes_it(self) -> None:
        """Getting a key moves it to the end so it is NOT evicted next."""
        mem = ShortTermMemory(max_entries=3)
        await mem.set("a", 1)
        await mem.set("b", 2)
        await mem.set("c", 3)

        # Access "a" to refresh it
        await mem.get("a")

        # Now adding "d" should evict "b" (the new oldest)
        await mem.set("d", 4)
        assert await mem.get("a") == 1  # still present
        assert await mem.get("b") is None  # evicted
        assert len(mem) == 3

    async def test_overwriting_key_does_not_grow_size(self) -> None:
        mem = ShortTermMemory(max_entries=2)
        await mem.set("x", 1)
        await mem.set("y", 2)
        await mem.set("x", 99)  # overwrite, not a new entry
        assert len(mem) == 2
        assert await mem.get("x") == 99


# ---------------------------------------------------------------------------
# ShortTermMemory — search
# ---------------------------------------------------------------------------


class TestShortTermMemorySearch:
    async def test_search_by_key(self, short_term_memory: ShortTermMemory) -> None:
        await short_term_memory.set("user_query", "What is AI?")
        await short_term_memory.set("system_response", "AI stands for...")
        results = await short_term_memory.search("user")
        assert len(results) == 1
        assert results[0].key == "user_query"

    async def test_search_by_value(self, short_term_memory: ShortTermMemory) -> None:
        await short_term_memory.set("msg1", "LangGraph is a framework")
        await short_term_memory.set("msg2", "AutoGen is another framework")
        results = await short_term_memory.search("framework")
        assert len(results) == 2

    async def test_search_case_insensitive(
        self, short_term_memory: ShortTermMemory
    ) -> None:
        await short_term_memory.set("note", "Hello World")
        results = await short_term_memory.search("hello")
        assert len(results) == 1

    async def test_search_top_k(self, short_term_memory: ShortTermMemory) -> None:
        for i in range(5):
            await short_term_memory.set(f"item_{i}", f"match_{i}")
        results = await short_term_memory.search("match", top_k=2)
        assert len(results) == 2

    async def test_search_no_match(self, short_term_memory: ShortTermMemory) -> None:
        await short_term_memory.set("a", "b")
        results = await short_term_memory.search("zzzzz")
        assert results == []


# ---------------------------------------------------------------------------
# SharedState — get / set / clear
# ---------------------------------------------------------------------------


class TestSharedStateBasics:
    async def test_set_and_get(self) -> None:
        state = SharedState()
        await state.set("key", "value")
        assert await state.get("key") == "value"

    async def test_get_missing_returns_none(self) -> None:
        state = SharedState()
        assert await state.get("missing") is None

    async def test_delete(self) -> None:
        state = SharedState()
        await state.set("x", 10)
        deleted = await state.delete("x")
        assert deleted is True
        assert await state.get("x") is None

    async def test_delete_missing_returns_false(self) -> None:
        state = SharedState()
        assert await state.delete("nope") is False

    async def test_clear(self) -> None:
        state = SharedState()
        await state.set("a", 1)
        await state.set("b", 2)
        await state.clear()
        assert await state.get("a") is None
        assert await state.get("b") is None

    async def test_get_all(self) -> None:
        state = SharedState()
        await state.set("x", 1)
        await state.set("y", 2)
        snapshot = await state.get_all()
        assert snapshot == {"x": 1, "y": 2}

    async def test_search(self) -> None:
        state = SharedState()
        await state.set("research_done", True)
        await state.set("code_done", False)
        results = await state.search("research")
        assert len(results) >= 1
        assert any("research" in r.key for r in results)


# ---------------------------------------------------------------------------
# SharedState — namespacing
# ---------------------------------------------------------------------------


class TestSharedStateNamespacing:
    async def test_different_namespaces_are_isolated(self) -> None:
        state_a = SharedState(namespace="ns_a")
        state_b = SharedState(namespace="ns_b")

        await state_a.set("key", "a_value")
        await state_b.set("key", "b_value")

        assert await state_a.get("key") == "a_value"
        assert await state_b.get("key") == "b_value"

    async def test_default_namespace(self) -> None:
        state = SharedState()
        assert state.namespace == "default"
        await state.set("test", 42)
        # Internally stored with "default:" prefix
        assert "default:test" in state._store

    async def test_custom_namespace(self) -> None:
        state = SharedState(namespace="workflow_1")
        await state.set("step", "done")
        assert "workflow_1:step" in state._store


# ---------------------------------------------------------------------------
# SharedState — subscribe / notify
# ---------------------------------------------------------------------------


class TestSharedStateSubscription:
    async def test_subscribe_gets_notified(self) -> None:
        state = SharedState()
        notifications: list[tuple[str, object]] = []

        async def on_change(key: str, value: object) -> None:
            notifications.append((key, value))

        await state.subscribe("status", on_change)
        await state.set("status", "running")
        await state.set("status", "completed")

        assert len(notifications) == 2
        assert notifications[0] == ("status", "running")
        assert notifications[1] == ("status", "completed")

    async def test_subscriber_error_does_not_crash(self) -> None:
        """A failing subscriber callback must not prevent the set from completing."""
        state = SharedState()

        async def bad_callback(key: str, value: object) -> None:
            raise ValueError("boom")

        await state.subscribe("x", bad_callback)
        # Should not raise
        await state.set("x", 123)
        assert await state.get("x") == 123
