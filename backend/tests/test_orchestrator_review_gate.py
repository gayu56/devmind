from pathlib import Path

from backend.agents.architect.agent import ArchitectAgent
from backend.agents.doc_agent.agent import DocAgent
from backend.agents.indexer.agent import IndexerAgent
from backend.agents.reviewer.agent import ReviewerAgent
from backend.connectors.pagindex.client import PagindexClient
from backend.contracts import AgentOutput, AgentStatus, TaskSpec
from backend.memory.service import MemoryService
from backend.memory.sqlite_store import SQLiteStore
from backend.memory.vector_store import VectorStore
from backend.orchestrator.engine import OrchestratorEngine


class StubCoderNoReview:
    async def run(self, task: TaskSpec, **kwargs) -> AgentOutput:
        return AgentOutput(
            agent="coder",
            status=AgentStatus.COMPLETE,
            content="done",
            raw={
                "handoff": {
                    "agent": "coder",
                    "status": "complete",
                    "files_modified": [],
                    "files_created": [],
                    "needs_review": False,
                    "review_priority": "low",
                    "needs_docs": True,
                    "doc_targets": [],
                    "flags": [],
                }
            },
        )


async def test_orchestrator_skips_reviewer_when_not_needed(tmp_path: Path) -> None:
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    (repo_dir / "main.py").write_text("print('x')\n", encoding="utf-8")

    sqlite = SQLiteStore(str(tmp_path / "devmind.db"))
    vector = VectorStore(url="http://localhost:6333", collection="test_chunks_gate")
    memory = MemoryService(sqlite_store=sqlite, vector_store=vector)
    await memory.init()

    engine = OrchestratorEngine(
        memory=memory,
        indexer=IndexerAgent(memory=memory, pagindex=PagindexClient()),
        architect=ArchitectAgent(memory=memory),
        coder=StubCoderNoReview(),  # type: ignore[arg-type]
        reviewer=ReviewerAgent(),
        doc_agent=DocAgent(),
    )
    task = TaskSpec(task_id="task-gate", title="Gate", prompt="Do stuff", repo_path=str(repo_dir))
    result = await engine.execute(task)
    reviewer = result.outputs["reviewer"]
    assert reviewer.raw.get("skipped") is True
    assert "skipped" in reviewer.content.lower()
