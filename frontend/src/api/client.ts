import type {
  RepoIndexResponse,
  RepoIndexStatus,
  RepoValidateResponse,
  SubmitTaskResponse,
  TaskArtifacts,
} from "../types";

const apiBase = import.meta.env.VITE_API_BASE?.replace(/\/$/, "") ?? "";

async function parseJson<T>(res: Response): Promise<T> {
  const text = await res.text();
  if (!res.ok) {
    let detail = text;
    try {
      const j = JSON.parse(text) as { detail?: unknown };
      if (typeof j.detail === "string") detail = j.detail;
      else if (Array.isArray(j.detail)) detail = JSON.stringify(j.detail);
    } catch {
      /* use raw text */
    }
    throw new Error(detail || `Request failed (${res.status})`);
  }
  if (!text) return {} as T;
  return JSON.parse(text) as T;
}

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${apiBase}/api/health`, { method: "GET" });
    if (!res.ok) return false;
    const data = (await res.json()) as { status?: string };
    return data.status === "ok";
  } catch {
    return false;
  }
}

export async function submitTask(body: {
  title: string;
  prompt: string;
  repo_path: string;
}): Promise<SubmitTaskResponse> {
  const res = await fetch(`${apiBase}/api/tasks`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return parseJson<SubmitTaskResponse>(res);
}

export async function fetchArtifacts(taskId: string): Promise<TaskArtifacts> {
  const res = await fetch(`${apiBase}/api/tasks/${encodeURIComponent(taskId)}/artifacts`);
  return parseJson<TaskArtifacts>(res);
}

export async function validateRepo(repo_path: string): Promise<RepoValidateResponse> {
  const res = await fetch(`${apiBase}/api/repos/validate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo_path }),
  });
  return parseJson<RepoValidateResponse>(res);
}

export async function fetchIndexStatus(repo_path: string): Promise<RepoIndexStatus> {
  const url = new URL(`${apiBase || ""}/api/repos/index-status`, window.location.origin);
  url.searchParams.set("repo_path", repo_path);
  const res = await fetch(url.toString());
  return parseJson<RepoIndexStatus>(res);
}

export async function triggerIndex(repo_path: string): Promise<RepoIndexResponse> {
  const res = await fetch(`${apiBase}/api/repos/index`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo_path }),
  });
  return parseJson<RepoIndexResponse>(res);
}
