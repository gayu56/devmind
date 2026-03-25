from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException

from backend.api.deps import build_engine
from backend.api.schemas import (
    GitCommitRequest,
    GitCommitResponse,
    RepoIndexResponse,
    RepoIndexStatusResponse,
    RepoPathRequest,
    RepoValidateResponse,
    SubmitTaskRequest,
    SubmitTaskResponse,
)
from backend.contracts import TaskSpec
from backend.orchestrator.engine import OrchestratorEngine
from backend.orchestrator.git_utils import GitError, checkout_new_branch, commit, ensure_git_repo, stage_paths
from backend.orchestrator.repo_utils import detect_stack, is_git_repo, is_readable_dir, normalize_repo_path

router = APIRouter(prefix="/api")
engine: OrchestratorEngine | None = None


def set_engine(orchestrator: OrchestratorEngine) -> None:
    global engine
    engine = orchestrator


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/repos/validate", response_model=RepoValidateResponse)
async def validate_repo(payload: RepoPathRequest) -> RepoValidateResponse:
    orchestrator = engine
    if orchestrator is None:
        orchestrator = build_engine()

    repo = normalize_repo_path(payload.repo_path)
    exists = repo.exists() and repo.is_dir()
    readable = exists and is_readable_dir(repo)
    git_repo = exists and is_git_repo(repo)
    stack = detect_stack(repo) if exists else []

    repo_key = str(repo.resolve()) if exists else str(repo)
    stored = await orchestrator.memory.get_repo(repo_key)
    if stored is None:
        await orchestrator.memory.upsert_repo(
            repo_key,
            detected_stack=stack,
            is_git_repo=git_repo,
        )
        stored = await orchestrator.memory.get_repo(repo_key)

    index_status = RepoIndexStatusResponse(
        indexed=bool((stored or {}).get("indexed", False)),
        chunk_count=int((stored or {}).get("chunk_count", 0)),
        last_indexed_at=(stored or {}).get("last_indexed_at"),
    )

    return RepoValidateResponse(
        repo_path=repo_key,
        exists=exists,
        readable=readable,
        is_git_repo=git_repo,
        detected_stack=stack,
        index_status=index_status,
    )


@router.get("/repos/index-status", response_model=RepoIndexStatusResponse)
async def get_index_status(repo_path: str) -> RepoIndexStatusResponse:
    orchestrator = engine
    if orchestrator is None:
        orchestrator = build_engine()
    repo = normalize_repo_path(repo_path)
    key = str(repo.resolve()) if repo.exists() else str(repo)
    stored = await orchestrator.memory.get_repo(key)
    return RepoIndexStatusResponse(
        indexed=bool((stored or {}).get("indexed", False)),
        chunk_count=int((stored or {}).get("chunk_count", 0)),
        last_indexed_at=(stored or {}).get("last_indexed_at"),
    )


@router.post("/repos/index", response_model=RepoIndexResponse)
async def index_repo(payload: RepoPathRequest) -> RepoIndexResponse:
    orchestrator = engine
    if orchestrator is None:
        orchestrator = build_engine()

    repo = normalize_repo_path(payload.repo_path)
    if not (repo.exists() and repo.is_dir()):
        raise HTTPException(status_code=400, detail="repo_path must be an existing directory")

    task = TaskSpec(
        task_id=str(uuid.uuid4()),
        title="Index repo",
        prompt="Index repo for search",
        repo_path=str(repo),
    )
    output = await orchestrator.indexer.run(task)
    chunk_count = int(output.raw.get("chunk_count", 0)) if isinstance(output.raw, dict) else 0
    await orchestrator.memory.upsert_repo(
        str(repo.resolve()),
        detected_stack=detect_stack(repo),
        is_git_repo=is_git_repo(repo),
        indexed=output.status.value == "complete",
        chunk_count=chunk_count,
        last_indexed_at=datetime.utcnow().isoformat(),
    )
    return RepoIndexResponse(status=output.status.value, chunk_count=chunk_count)


@router.post("/repos/git/commit", response_model=GitCommitResponse)
async def git_commit_changes(payload: GitCommitRequest) -> GitCommitResponse:
    orchestrator = engine
    if orchestrator is None:
        orchestrator = build_engine()

    repo = normalize_repo_path(payload.repo_path).resolve()
    if not (repo.exists() and repo.is_dir()):
        raise HTTPException(status_code=400, detail="repo_path must be an existing directory")

    try:
        ensure_git_repo(repo)
    except GitError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    result = await orchestrator.memory.get_result(payload.task_id)
    if not result or not result.handoff:
        raise HTTPException(status_code=404, detail="task result/handoff not found")

    paths = sorted(set((result.handoff.files_created or []) + (result.handoff.files_modified or [])))
    if not paths:
        raise HTTPException(status_code=400, detail="no changed files found in handoff")

    branch_name = payload.branch_name or f"devmind/task-{payload.task_id[:8]}"
    commit_message = payload.commit_message or f"DevMind: apply task {payload.task_id}"

    try:
        checkout_new_branch(repo, branch_name)
        stage_paths(repo, paths)
        sha = commit(repo, commit_message)
    except GitError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return GitCommitResponse(branch_name=branch_name, commit_sha=sha)


@router.post("/tasks", response_model=SubmitTaskResponse)
async def submit_task(payload: SubmitTaskRequest) -> SubmitTaskResponse:
    orchestrator = engine
    if orchestrator is None:
        orchestrator = build_engine()
    task = TaskSpec(
        task_id=str(uuid.uuid4()),
        title=payload.title,
        prompt=payload.prompt,
        repo_path=payload.repo_path,
    )
    result = await orchestrator.execute(task)
    return SubmitTaskResponse(task_id=task.task_id, status=result.status.value)


@router.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    orchestrator = engine
    if orchestrator is None:
        raise HTTPException(status_code=503, detail="engine not initialized")
    result = await orchestrator.memory.get_result(task_id)
    if not result:
        raise HTTPException(status_code=404, detail="task not found")
    return result


@router.get("/tasks/{task_id}/artifacts")
async def get_task_artifacts(task_id: str) -> dict:
    orchestrator = engine
    if orchestrator is None:
        raise HTTPException(status_code=503, detail="engine not initialized")
    result = await orchestrator.memory.get_result(task_id)
    if not result:
        raise HTTPException(status_code=404, detail="task not found")
    return {
        "task_id": result.task_id,
        "status": result.status.value,
        "handoff": result.handoff.model_dump() if result.handoff else None,
        "outputs": {k: v.model_dump() for k, v in result.outputs.items()},
        "findings": [f.model_dump() for f in result.findings],
    }
