from __future__ import annotations

from pathlib import Path

from backend.agents.base import BaseAgent
from backend.connectors.pagindex.client import PagindexClient
from backend.contracts import AgentOutput, AgentStatus, Chunk, TaskSpec
from backend.memory.service import MemoryService


class IndexerAgent(BaseAgent):
    name = "indexer"

    def __init__(self, memory: MemoryService, pagindex: PagindexClient) -> None:
        self.memory = memory
        self.pagindex = pagindex

    async def run(self, task: TaskSpec, **kwargs) -> AgentOutput:
        repo = Path(task.repo_path)
        if not repo.exists():
            return AgentOutput(
                agent=self.name,
                status=AgentStatus.FAILED,
                content=f"Repo path not found: {task.repo_path}",
                flags=["missing_repo_path"],
            )

        chunks: list[Chunk] = []
        allowed = {".py", ".ts", ".tsx", ".js", ".md", ".json"}
        for file in repo.rglob("*"):
            if not file.is_file() or file.suffix.lower() not in allowed:
                continue
            try:
                content = file.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            rel_path = str(file.relative_to(repo))
            chunks.extend(self.pagindex.build_chunks(file_path=rel_path, content=content))

        self.memory.upsert_chunks(chunks)
        return AgentOutput(
            agent=self.name,
            status=AgentStatus.COMPLETE,
            content=f"Indexed {len(chunks)} chunks",
            raw={"chunk_count": len(chunks)},
        )
