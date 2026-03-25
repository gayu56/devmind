from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


class ReviewPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Chunk(BaseModel):
    chunk_id: str
    file_path: str
    content: str
    start_line: int = 1
    end_line: int = 1
    score: float = 0.0
    language: str | None = None


class SourceFile(BaseModel):
    path: str
    language: str | None = None
    checksum: str | None = None


class RetrievalContext(BaseModel):
    repo_summary: str = ""
    detected_stack: list[str] = Field(default_factory=list)
    architecture_notes: str = ""
    chunks: list[Chunk] = Field(default_factory=list)
    source_files: list[SourceFile] = Field(default_factory=list)
    confidence: float = 0.0


class TaskSpec(BaseModel):
    task_id: str
    title: str
    prompt: str
    repo_path: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentOutput(BaseModel):
    agent: str
    status: AgentStatus
    content: str
    files_modified: list[str] = Field(default_factory=list)
    files_created: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)
    raw: dict[str, Any] = Field(default_factory=dict)


class ReviewFinding(BaseModel):
    severity: str
    message: str
    location: str | None = None


class HandoffContract(BaseModel):
    agent: str = "coder"
    status: AgentStatus = AgentStatus.COMPLETE
    files_modified: list[str] = Field(default_factory=list)
    files_created: list[str] = Field(default_factory=list)
    needs_review: bool = True
    review_priority: ReviewPriority = ReviewPriority.MEDIUM
    needs_docs: bool = True
    doc_targets: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)


class TaskResult(BaseModel):
    task_id: str
    status: AgentStatus
    outputs: dict[str, AgentOutput] = Field(default_factory=dict)
    findings: list[ReviewFinding] = Field(default_factory=list)
    handoff: HandoffContract | None = None
    error: str | None = None
