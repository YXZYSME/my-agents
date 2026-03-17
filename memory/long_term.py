"""Long-term memory — vector database backed storage."""

from __future__ import annotations

import logging
import time
from typing import Any

from memory.base import BaseMemory, MemoryEntry

logger = logging.getLogger(__name__)


class LongTermMemory(BaseMemory):
    """Vector database backed long-term memory.

    Stores memories with vector embeddings for semantic search.
    Supports ChromaDB as the default backend. Falls back to in-memory
    storage if ChromaDB is not available.

    Example:
        memory = LongTermMemory(collection_name="agent_memories")
        await memory.set("fact_1", "LangGraph uses StateGraph for workflows")
        results = await memory.search("workflow frameworks", top_k=3)
    """

    def __init__(
        self,
        *,
        collection_name: str = "memories",
        persist_directory: str | None = None,
    ) -> None:
        self.collection_name = collection_name
        self.persist_directory = persist_directory
        self._collection: Any = None
        self._fallback_store: dict[str, MemoryEntry] = {}
        self._use_fallback = False

    async def _ensure_collection(self) -> None:
        """Initialize the ChromaDB collection, falling back to dict if unavailable."""
        if self._collection is not None or self._use_fallback:
            return

        try:
            import chromadb

            if self.persist_directory:
                client = chromadb.PersistentClient(path=self.persist_directory)
            else:
                client = chromadb.Client()

            self._collection = client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info("Using ChromaDB collection: %s", self.collection_name)
        except ImportError:
            logger.warning("ChromaDB not installed, using in-memory fallback")
            self._use_fallback = True

    async def get(self, key: str) -> Any | None:
        """Retrieve a value by key.

        Args:
            key: The memory key.

        Returns:
            The stored value, or None if not found.
        """
        await self._ensure_collection()

        if self._use_fallback:
            entry = self._fallback_store.get(key)
            return entry.value if entry else None

        results = self._collection.get(ids=[key])
        if results["documents"] and results["documents"][0]:
            return results["documents"][0]
        return None

    async def set(self, key: str, value: Any, **metadata: Any) -> None:
        """Store a value with optional metadata.

        Args:
            key: The memory key.
            value: The value to store (will be converted to string for embedding).
            **metadata: Additional metadata.
        """
        await self._ensure_collection()
        str_value = str(value)

        if self._use_fallback:
            self._fallback_store[key] = MemoryEntry(
                key=key, value=str_value, metadata=metadata, timestamp=time.time()
            )
            return

        self._collection.upsert(
            ids=[key],
            documents=[str_value],
            metadatas=[{**metadata, "timestamp": time.time()}],
        )

    async def delete(self, key: str) -> bool:
        """Delete an entry by key.

        Args:
            key: The memory key.

        Returns:
            True if found and deleted.
        """
        await self._ensure_collection()

        if self._use_fallback:
            return self._fallback_store.pop(key, None) is not None

        try:
            self._collection.delete(ids=[key])
            return True
        except Exception:
            return False

    async def search(self, query: str, *, top_k: int = 5) -> list[MemoryEntry]:
        """Search by semantic similarity.

        Args:
            query: Natural language search query.
            top_k: Maximum results.

        Returns:
            Matching entries ranked by similarity.
        """
        await self._ensure_collection()

        if self._use_fallback:
            query_lower = query.lower()
            matches = []
            for entry in self._fallback_store.values():
                if query_lower in str(entry.value).lower():
                    matches.append(entry)
                if len(matches) >= top_k:
                    break
            return matches

        results = self._collection.query(query_texts=[query], n_results=top_k)

        entries = []
        for i, doc in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i] if results["metadatas"] else {}
            entry_id = results["ids"][0][i]
            entries.append(
                MemoryEntry(
                    key=entry_id,
                    value=doc,
                    metadata=meta,
                    timestamp=meta.get("timestamp", 0.0),
                )
            )
        return entries

    async def clear(self) -> None:
        """Clear all entries."""
        if self._use_fallback:
            self._fallback_store.clear()
            return

        if self._collection is not None:
            # ChromaDB: delete and recreate collection
            try:
                import chromadb

                client = chromadb.Client()
                client.delete_collection(self.collection_name)
                self._collection = client.get_or_create_collection(
                    name=self.collection_name
                )
            except Exception:
                logger.warning("Failed to clear ChromaDB collection")
