import subprocess
from pathlib import Path

import pytest

from backend.contracts import AgentStatus, HandoffContract, TaskResult
from backend.memory.sqlite_store import SQLiteStore
from backend.orchestrator.git_utils import GitError, commit, ensure_git_repo, stage_paths


def _git_available() -> bool:
    try:
        subprocess.run(["git", "--version"], check=True, capture_output=True, text=True)
        return True
    except Exception:
        return False


@pytest.mark.skipif(not _git_available(), reason="git not available")
async def test_git_commit_flow_with_handoff_paths(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=str(repo), check=True, capture_output=True, text=True)
    (repo / "a.txt").write_text("one\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=str(repo), check=True, capture_output=True, text=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=str(repo), check=True, capture_output=True, text=True)

    # simulate devmind task result with changed file
    (repo / "a.txt").write_text("two\n", encoding="utf-8")

    ensure_git_repo(repo)
    stage_paths(repo, ["a.txt"])
    sha = commit(repo, "DevMind test commit")
    assert len(sha) >= 7


def test_ensure_git_repo_errors(tmp_path: Path) -> None:
    with pytest.raises(GitError):
        ensure_git_repo(tmp_path)

