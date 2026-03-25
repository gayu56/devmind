from __future__ import annotations

import subprocess
from pathlib import Path


class GitError(RuntimeError):
    pass


def _run_git(repo: Path, args: list[str]) -> str:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(repo),
            check=True,
            capture_output=True,
            text=True,
        )
        return (proc.stdout or "").strip()
    except FileNotFoundError as exc:
        raise GitError("git not found on PATH") from exc
    except subprocess.CalledProcessError as exc:
        stderr = (exc.stderr or "").strip()
        stdout = (exc.stdout or "").strip()
        msg = stderr or stdout or f"git {' '.join(args)} failed"
        raise GitError(msg) from exc


def ensure_git_repo(repo: Path) -> None:
    if not (repo / ".git").exists():
        raise GitError("not a git repository")
    _run_git(repo, ["rev-parse", "--is-inside-work-tree"])


def checkout_new_branch(repo: Path, branch_name: str) -> None:
    _run_git(repo, ["checkout", "-b", branch_name])


def stage_paths(repo: Path, paths: list[str]) -> None:
    if not paths:
        return
    _run_git(repo, ["add", "--", *paths])


def commit(repo: Path, message: str) -> str:
    _run_git(repo, ["commit", "-m", message])
    sha = _run_git(repo, ["rev-parse", "HEAD"])
    return sha

