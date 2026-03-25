from __future__ import annotations

import json
from datetime import datetime

import aiosqlite

from backend.contracts import AgentStatus, TaskResult, TaskSpec


class SQLiteStore:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    async def init(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    prompt TEXT NOT NULL,
                    repo_path TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    metadata TEXT NOT NULL
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS task_results (
                    task_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS repos (
                    repo_path TEXT PRIMARY KEY,
                    detected_stack TEXT NOT NULL,
                    is_git_repo INTEGER NOT NULL,
                    indexed INTEGER NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    last_indexed_at TEXT
                )
                """
            )
            await db.commit()

    async def save_task(self, task: TaskSpec) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO tasks(task_id, title, prompt, repo_path, created_at, metadata)
                VALUES(?, ?, ?, ?, ?, ?)
                """,
                (
                    task.task_id,
                    task.title,
                    task.prompt,
                    task.repo_path,
                    task.created_at.isoformat(),
                    json.dumps(task.metadata),
                ),
            )
            await db.commit()

    async def save_result(self, result: TaskResult) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO task_results(task_id, status, payload, updated_at)
                VALUES(?, ?, ?, ?)
                """,
                (
                    result.task_id,
                    result.status.value,
                    result.model_dump_json(),
                    datetime.utcnow().isoformat(),
                ),
            )
            await db.commit()

    async def get_result(self, task_id: str) -> TaskResult | None:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT payload FROM task_results WHERE task_id = ?",
                (task_id,),
            )
            row = await cursor.fetchone()
        if not row:
            return None
        return TaskResult.model_validate_json(row[0])

    async def create_queued_result(self, task_id: str) -> TaskResult:
        result = TaskResult(task_id=task_id, status=AgentStatus.QUEUED)
        await self.save_result(result)
        return result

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
        current = await self.get_repo(repo_path)
        merged = {
            "repo_path": repo_path,
            "detected_stack": detected_stack if detected_stack is not None else (current or {}).get("detected_stack", []),
            "is_git_repo": is_git_repo if is_git_repo is not None else bool((current or {}).get("is_git_repo", False)),
            "indexed": indexed if indexed is not None else bool((current or {}).get("indexed", False)),
            "chunk_count": chunk_count if chunk_count is not None else int((current or {}).get("chunk_count", 0)),
            "last_indexed_at": last_indexed_at if last_indexed_at is not None else (current or {}).get("last_indexed_at"),
        }
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO repos(repo_path, detected_stack, is_git_repo, indexed, chunk_count, last_indexed_at)
                VALUES(?, ?, ?, ?, ?, ?)
                """,
                (
                    merged["repo_path"],
                    json.dumps(merged["detected_stack"]),
                    1 if merged["is_git_repo"] else 0,
                    1 if merged["indexed"] else 0,
                    merged["chunk_count"],
                    merged["last_indexed_at"],
                ),
            )
            await db.commit()

    async def get_repo(self, repo_path: str) -> dict | None:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT repo_path, detected_stack, is_git_repo, indexed, chunk_count, last_indexed_at FROM repos WHERE repo_path = ?",
                (repo_path,),
            )
            row = await cursor.fetchone()
        if not row:
            return None
        return {
            "repo_path": row[0],
            "detected_stack": json.loads(row[1]) if row[1] else [],
            "is_git_repo": bool(row[2]),
            "indexed": bool(row[3]),
            "chunk_count": int(row[4]),
            "last_indexed_at": row[5],
        }
