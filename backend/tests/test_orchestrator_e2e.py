from pathlib import Path

from backend.agents.architect.agent import ArchitectAgent
from backend.agents.coder.agent import CoderAgent
from backend.agents.doc_agent.agent import DocAgent
from backend.agents.indexer.agent import IndexerAgent
from backend.agents.reviewer.agent import ReviewerAgent
from backend.connectors.openrouter.client import OpenRouterClient
from backend.connectors.pagindex.client import PagindexClient
from backend.contracts import AgentStatus, TaskSpec
from backend.memory.service import MemoryService
from backend.memory.sqlite_store import SQLiteStore
from backend.memory.vector_store import VectorStore
from backend.orchestrator.engine import OrchestratorEngine


async def test_orchestrator_end_to_end(tmp_path: Path) -> None:
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    (repo_dir / "main.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")

    sqlite = SQLiteStore(str(tmp_path / "devmind.db"))
    vector = VectorStore(url="http://localhost:6333", collection="test_chunks")
    memory = MemoryService(sqlite_store=sqlite, vector_store=vector)
    await memory.init()

    engine = OrchestratorEngine(
        memory=memory,
        indexer=IndexerAgent(memory=memory, pagindex=PagindexClient()),
        architect=ArchitectAgent(memory=memory),
        coder=CoderAgent(llm=OpenRouterClient(base_url="https://openrouter.ai/api/v1", api_key="", model="x")),
        reviewer=ReviewerAgent(),
        doc_agent=DocAgent(),
    )
    task = TaskSpec(
        task_id="task-1",
        title="Add tests",
        prompt="Write tests for add function",
        repo_path=str(repo_dir),
    )

    result = await engine.execute(task)
    assert result.status == AgentStatus.COMPLETE
    assert "coder" in result.outputs
    assert result.handoff is not None
