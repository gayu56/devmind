export type AgentStatus = "queued" | "running" | "complete" | "failed";

export interface AgentOutput {
  agent: string;
  status: AgentStatus;
  content: string;
  files_modified: string[];
  files_created: string[];
  flags: string[];
  raw: Record<string, unknown>;
}

export interface ReviewFinding {
  severity: string;
  message: string;
  location?: string | null;
}

export interface Handoff {
  agent: string;
  status: AgentStatus;
  files_modified: string[];
  files_created: string[];
  needs_review: boolean;
  review_priority: string;
  needs_docs: boolean;
  doc_targets: string[];
  flags: string[];
}

export interface TaskArtifacts {
  task_id: string;
  status: AgentStatus;
  handoff: Handoff | null;
  outputs: Record<string, AgentOutput>;
  findings: ReviewFinding[];
}

export interface FileChange {
  path: string;
  change_type: "created" | "modified";
  diff: string;
}

export interface SubmitTaskResponse {
  task_id: string;
  status: string;
}

export interface RepoIndexStatus {
  indexed: boolean;
  chunk_count: number;
  last_indexed_at: string | null;
}

export interface RepoValidateResponse {
  repo_path: string;
  exists: boolean;
  readable: boolean;
  is_git_repo: boolean;
  detected_stack: string[];
  index_status: RepoIndexStatus;
}

export interface RepoIndexResponse {
  status: string;
  chunk_count: number;
}
