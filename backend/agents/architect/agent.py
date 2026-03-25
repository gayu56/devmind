from __future__ import annotations

from backend.agents.base import BaseAgent
from backend.contracts import AgentOutput, AgentStatus, RetrievalContext, TaskSpec
from backend.memory.service import MemoryService


class ArchitectAgent(BaseAgent):
    name = "architect"

    def __init__(self, memory: MemoryService) -> None:
        self.memory = memory

    async def run(self, task: TaskSpec, **kwargs) -> AgentOutput:
        chunks = self.memory.search_chunks(task.prompt, limit=8)
        architecture_notes = (
            "Architecture summary based on nearest chunks:\n"
            + "\n".join(f"- {chunk.file_path}:{chunk.start_line}-{chunk.end_line}" for chunk in chunks)
        )
        context = RetrievalContext(
            architecture_notes=architecture_notes,
            chunks=chunks,
            confidence=0.75 if chunks else 0.1,
        )
        return AgentOutput(
            agent=self.name,
            status=AgentStatus.COMPLETE,
            content=context.model_dump_json(indent=2),
            raw=context.model_dump(),
        )
