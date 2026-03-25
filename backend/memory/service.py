from __future__ import annotations

from backend.contracts import Chunk, TaskResult, TaskSpec
from backend.memory.sqlite_store import SQLiteStore
from backend.memory.vector_store import VectorStore


class MemoryService:
    def __init__(self, sqlite_store: SQLiteStore, vector_store: VectorStore) -> None:
        self.sqlite_store = sqlite_store
        self.vector_store = vector_store

    async def init(self) -> None:
        await self.sqlite_store.init()
        self.vector_store.ensure_collection()

    async def save_task(self, task: TaskSpec) -> None:
        await self.sqlite_store.save_task(task)
        await self.sqlite_store.create_queued_result(task.task_id)

    async def save_result(self, result: TaskResult) -> None:
        await self.sqlite_store.save_result(result)

    async def get_result(self, task_id: str) -> TaskResult | None:
        return await self.sqlite_store.get_result(task_id)

    async def upsert_repo(
        self,
        repo_path: str,
        *,
        detected_stack: list[str] | None = None,
        is_git_repo: bool | None = None,
        indexed: bool | None = None,
        chunk_count: int | None = None,
        last_indexed_at: str | None = None,
    ) -> None:
        await self.sqlite_store.upsert_repo(
            repo_path,
            detected_stack=detected_stack,
            is_git_repo=is_git_repo,
            indexed=indexed,
            chunk_count=chunk_count,
            last_indexed_at=last_indexed_at,
        )

    async def get_repo(self, repo_path: str) -> dict | None:
        return await self.sqlite_store.get_repo(repo_path)

    def upsert_chunks(self, chunks: list[Chunk]) -> None:
        self.vector_store.upsert_chunks(chunks)

    def search_chunks(self, query: str, limit: int = 5) -> list[Chunk]:
        return self.vector_store.search(query=query, limit=limit)
