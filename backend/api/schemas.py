from __future__ import annotations

from pydantic import BaseModel, Field


class SubmitTaskRequest(BaseModel):
    title: str = Field(min_length=1)
    prompt: str = Field(min_length=1)
    repo_path: str = Field(min_length=1)


class SubmitTaskResponse(BaseModel):
    task_id: str
    status: str


class RepoPathRequest(BaseModel):
    repo_path: str = Field(min_length=1)


class RepoIndexStatusResponse(BaseModel):
    indexed: bool
    chunk_count: int
    last_indexed_at: str | None = None


class RepoValidateResponse(BaseModel):
    repo_path: str
    exists: bool
    readable: bool
    is_git_repo: bool
    detected_stack: list[str]
    index_status: RepoIndexStatusResponse


class RepoIndexResponse(BaseModel):
    status: str
    chunk_count: int


class GitCommitRequest(BaseModel):
    repo_path: str = Field(min_length=1)
    task_id: str = Field(min_length=1)
    branch_name: str | None = None
    commit_message: str | None = None


class GitCommitResponse(BaseModel):
    branch_name: str
    commit_sha: str
