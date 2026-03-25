from __future__ import annotations

import asyncio
import logging

from backend.agents.architect.agent import ArchitectAgent
from backend.agents.coder.agent import CoderAgent
from backend.agents.doc_agent.agent import DocAgent
from backend.agents.indexer.agent import IndexerAgent
from backend.agents.reviewer.agent import ReviewerAgent
from backend.config import settings
from backend.contracts import AgentStatus, HandoffContract, ReviewFinding, TaskResult, TaskSpec
from backend.memory.service import MemoryService

logger = logging.getLogger(__name__)


class OrchestratorEngine:
    def __init__(
        self,
        memory: MemoryService,
        indexer: IndexerAgent,
        architect: ArchitectAgent,
        coder: CoderAgent,
        reviewer: ReviewerAgent,
        doc_agent: DocAgent,
    ) -> None:
        self.memory = memory
        self.indexer = indexer
        self.architect = architect
        self.coder = coder
        self.reviewer = reviewer
        self.doc_agent = doc_agent

    async def _run_with_retry(self, coro_factory, agent_name: str):
        last_error: Exception | None = None
        for attempt in range(settings.max_retries + 1):
            try:
                return await asyncio.wait_for(
                    coro_factory(),
                    timeout=settings.task_timeout_seconds,
                )
            except Exception as exc:
                last_error = exc
                logger.warning("%s attempt %s failed: %s", agent_name, attempt + 1, exc)
        raise RuntimeError(f"{agent_name} exhausted retries: {last_error}")

    async def execute(self, task: TaskSpec) -> TaskResult:
        await self.memory.save_task(task)
        result = TaskResult(task_id=task.task_id, status=AgentStatus.RUNNING)
        await self.memory.save_result(result)

        try:
            index_output = await self._run_with_retry(lambda: self.indexer.run(task), "indexer")
            architect_output = await self._run_with_retry(
                lambda: self.architect.run(task),
                "architect",
            )
            architect_raw = architect_output.raw
            coder_output = await self._run_with_retry(
                lambda: self.coder.run(
                    task,
                    architecture_notes=architect_raw.get("architecture_notes", ""),
                    retrieved_chunks=architect_raw.get("chunks", []),
                ),
                "coder",
            )
            handoff = HandoffContract.model_validate(
                coder_output.raw.get("handoff", HandoffContract().model_dump())
            )
            if handoff.needs_review:
                reviewer_output = await self._run_with_retry(
                    lambda: self.reviewer.run(task, coder_output=coder_output.content),
                    "reviewer",
                )
            else:
                reviewer_output = self.reviewer_output_skipped()
            doc_output = await self._run_with_retry(
                lambda: self.doc_agent.run(task, coder_output=coder_output.content),
                "doc_agent",
            )

            findings = []
            if reviewer_output.flags:
                findings = [ReviewFinding(severity="high", message=f) for f in reviewer_output.flags]

            result = TaskResult(
                task_id=task.task_id,
                status=AgentStatus.COMPLETE if not findings else AgentStatus.FAILED,
                outputs={
                    "indexer": index_output,
                    "architect": architect_output,
                    "coder": coder_output,
                    "reviewer": reviewer_output,
                    "doc_agent": doc_output,
                },
                findings=findings,
                handoff=handoff,
            )
        except Exception as exc:
            result = TaskResult(
                task_id=task.task_id,
                status=AgentStatus.FAILED,
                error=str(exc),
            )

        await self.memory.save_result(result)
        return result

    @staticmethod
    def reviewer_output_skipped():
        from backend.contracts import AgentOutput

        return AgentOutput(
            agent="reviewer",
            status=AgentStatus.COMPLETE,
            content="Reviewer skipped (handoff.needs_review = false)",
            raw={"skipped": True},
        )
