from pathlib import Path

from backend.agents.coder.agent import CoderAgent
from backend.contracts import TaskSpec


class StubLLM:
    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        return """
{
  "summary": "Applied file updates.",
  "file_writes": [
    {
      "path": "src/new_file.py",
      "content": "def hello():\\n    return 'hi'\\n"
    }
  ],
  "handoff": {
    "agent": "coder",
    "status": "complete",
    "needs_review": false,
    "review_priority": "low",
    "needs_docs": true,
    "flags": []
  }
}
"""


async def test_coder_agent_writes_files_and_populates_handoff(tmp_path: Path) -> None:
    repo_path = tmp_path / "repo"
    repo_path.mkdir()
    agent = CoderAgent(llm=StubLLM())  # type: ignore[arg-type]
    task = TaskSpec(task_id="t1", title="write", prompt="create file", repo_path=str(repo_path))

    out = await agent.run(task)
    target = repo_path / "src" / "new_file.py"
    assert target.exists()
    assert "src/new_file.py" in out.files_created
    assert out.raw["handoff"]["needs_review"] is False
    assert len(out.raw["file_changes"]) == 1
