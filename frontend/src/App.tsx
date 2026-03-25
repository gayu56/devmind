import { useCallback, useEffect, useMemo, useState } from "react";
import { checkHealth, fetchArtifacts, submitTask, triggerIndex, validateRepo } from "./api/client";
import { MarkdownOutput } from "./components/MarkdownOutput";
import type {
  AgentOutput,
  AgentStatus,
  FileChange,
  RepoValidateResponse,
  TaskArtifacts,
} from "./types";

const PIPELINE = ["indexer", "architect", "coder", "reviewer", "doc_agent"] as const;
type PipelineStep = (typeof PIPELINE)[number];

function agentStepLabel(key: PipelineStep): string {
  if (key === "doc_agent") return "Documentation";
  return key.charAt(0).toUpperCase() + key.slice(1).replace("_", " ");
}

function stepTabClass(status: AgentStatus | undefined, active: boolean): string {
  const base = "step-tab";
  if (active) return `${base} active`;
  if (status === "complete") return `${base} complete`;
  if (status === "failed") return `${base} failed`;
  return base;
}

function badgeClass(status: AgentStatus): string {
  return `badge ${status}`;
}

function readFileChanges(output: AgentOutput | undefined): FileChange[] {
  if (!output) return [];
  const raw = output.raw as { file_changes?: unknown };
  return Array.isArray(raw.file_changes) ? (raw.file_changes as FileChange[]) : [];
}

type TaskTemplateKey = "bugfix" | "refactor" | "add_tests" | "add_endpoint" | "write_docs";

const TASK_TEMPLATES: Record<
  TaskTemplateKey,
  { label: string; title: string; prompt: (repoPath: string) => string }
> = {
  bugfix: {
    label: "Bug fix",
    title: "Fix a bug",
    prompt: () => `## Goal
Fix the reported bug with minimal changes.

## Constraints
- Keep existing patterns, naming, and structure
- Avoid adding new dependencies unless absolutely necessary
- Add/adjust tests: happy path + one edge case + one failure case
- No broad refactors unrelated to the bug

## Details
Describe the bug, reproduction steps, expected vs actual behavior, and any error logs.`,
  },
  refactor: {
    label: "Refactor",
    title: "Refactor module",
    prompt: () => `## Goal
Refactor the target module to improve maintainability without changing behavior.

## Constraints
- No user-visible behavior changes unless explicitly requested
- Keep public APIs stable
- Add/adjust tests to prevent regressions

## Details
Specify the module/files, current pain points, and desired end state.`,
  },
  add_tests: {
    label: "Add tests",
    title: "Add tests",
    prompt: () => `## Goal
Add tests for the specified behavior and edge cases.

## Constraints
- Use the existing test framework and conventions
- Test at least: happy path + one edge case + one failure case
- Don’t refactor production code unless required for testability (keep minimal)

## Details
List files/functions and the scenarios to cover.`,
  },
  add_endpoint: {
    label: "Add endpoint",
    title: "Add API endpoint",
    prompt: () => `## Goal
Add a new API endpoint.

## Constraints
- Follow existing API patterns (routing, schemas, error responses)
- Validate inputs and handle failures explicitly
- Add tests for the endpoint

## Details
Provide method + path, request/response schema, auth requirements, and examples.`,
  },
  write_docs: {
    label: "Write docs",
    title: "Write docs",
    prompt: (repoPath) => `## Goal
Improve documentation for this repository.

## Constraints
- Keep docs accurate to what exists in the code
- Include run steps, configuration, and a short architecture overview

## Context
Repo path: ${repoPath || "(set repository path)"}\n`,
  },
};

export default function App() {
  const [online, setOnline] = useState<boolean | null>(null);
  const [title, setTitle] = useState("");
  const [prompt, setPrompt] = useState("");
  const [repoPath, setRepoPath] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [artifacts, setArtifacts] = useState<TaskArtifacts | null>(null);
  const [activeStep, setActiveStep] = useState<PipelineStep>("coder");
  const [template, setTemplate] = useState<TaskTemplateKey>("bugfix");

  const [repoInfo, setRepoInfo] = useState<RepoValidateResponse | null>(null);
  const [repoLoading, setRepoLoading] = useState(false);
  const [repoError, setRepoError] = useState<string | null>(null);
  const [indexing, setIndexing] = useState(false);

  const canRun = useMemo(() => {
    if (online === false) return false;
    if (!title.trim() || !prompt.trim() || !repoPath.trim()) return false;
    return true;
  }, [online, title, prompt, repoPath]);

  const refreshHealth = useCallback(async () => {
    setOnline(await checkHealth());
  }, []);

  useEffect(() => {
    void refreshHealth();
    const id = window.setInterval(refreshHealth, 12_000);
    return () => window.clearInterval(id);
  }, [refreshHealth]);

  useEffect(() => {
    if (artifacts?.outputs?.coder) setActiveStep("coder");
  }, [artifacts?.task_id]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setArtifacts(null);
    setLoading(true);
    try {
      const res = await submitTask({ title, prompt, repo_path: repoPath });
      const data = await fetchArtifacts(res.task_id);
      setArtifacts(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  function applyTemplate() {
    const t = TASK_TEMPLATES[template];
    setTitle(t.title);
    setPrompt(t.prompt(repoPath));
  }

  async function handleValidateRepo() {
    setRepoError(null);
    setRepoLoading(true);
    try {
      const info = await validateRepo(repoPath);
      setRepoInfo(info);
    } catch (err) {
      setRepoError(err instanceof Error ? err.message : "Failed to validate repo");
      setRepoInfo(null);
    } finally {
      setRepoLoading(false);
    }
  }

  async function handleIndexRepo() {
    if (!repoPath.trim()) return;
    setRepoError(null);
    setIndexing(true);
    try {
      await triggerIndex(repoPath);
      const info = await validateRepo(repoPath);
      setRepoInfo(info);
    } catch (err) {
      setRepoError(err instanceof Error ? err.message : "Failed to index repo");
    } finally {
      setIndexing(false);
    }
  }

  return (
    <div className="shell">
      <header className="header">
        <div className="brand">
          <div className="brand-mark">DM</div>
          <div className="brand-text">
            <h1>DevMind</h1>
            <p>Multi-agent pipeline: index → architect → code → review → docs</p>
          </div>
        </div>
        <div
          className={`status-pill ${online === true ? "online" : online === false ? "offline" : ""}`}
          title="Backend /api/health"
        >
          <span className="dot" aria-hidden />
          {online === null ? "Checking API…" : online ? "API connected" : "API offline"}
        </div>
      </header>

      <div className="layout">
        <section className="card">
          <h2>New task</h2>
          <p className="card-sub">
            Point to a local repo folder and describe what you want the coder to do. The run may take
            a minute while agents execute.
          </p>
          <form onSubmit={handleSubmit}>
            <div className="field">
              <label htmlFor="template">Task template</label>
              <div className="row">
                <select
                  id="template"
                  value={template}
                  onChange={(e) => setTemplate(e.target.value as TaskTemplateKey)}
                  className="select"
                >
                  {Object.entries(TASK_TEMPLATES).map(([key, value]) => (
                    <option key={key} value={key}>
                      {value.label}
                    </option>
                  ))}
                </select>
                <button type="button" className="btn-secondary" onClick={applyTemplate}>
                  Apply
                </button>
              </div>
              <p className="hint">Use a template to prefill title + constraints.</p>
            </div>
            <div className="field">
              <label htmlFor="title">Title</label>
              <input
                id="title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Add unit tests for auth helpers"
                required
                autoComplete="off"
              />
            </div>
            <div className="field">
              <label htmlFor="prompt">Task / instructions</label>
              <textarea
                id="prompt"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Be specific: files to touch, behavior, constraints…"
                required
              />
            </div>
            <div className="field">
              <label htmlFor="repo">Repository path</label>
              <div className="row">
                <input
                  id="repo"
                  value={repoPath}
                  onChange={(e) => setRepoPath(e.target.value)}
                  placeholder="C:\\path\\to\\your\\repo or /home/you/project"
                  required
                  autoComplete="off"
                />
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={handleValidateRepo}
                  disabled={repoLoading || !repoPath.trim()}
                >
                  {repoLoading ? "Validating…" : "Validate"}
                </button>
              </div>
              <p className="hint">Absolute path on the machine where the API is running.</p>
              {repoInfo && (
                <div className="repo-card">
                  <div className="repo-row">
                    <span className="repo-k">Exists</span>
                    <span className={`repo-v ${repoInfo.exists ? "ok" : "bad"}`}>
                      {repoInfo.exists ? "Yes" : "No"}
                    </span>
                    <span className="repo-k">Readable</span>
                    <span className={`repo-v ${repoInfo.readable ? "ok" : "bad"}`}>
                      {repoInfo.readable ? "Yes" : "No"}
                    </span>
                    <span className="repo-k">Git</span>
                    <span className={`repo-v ${repoInfo.is_git_repo ? "ok" : ""}`}>
                      {repoInfo.is_git_repo ? "Repo" : "No"}
                    </span>
                  </div>
                  <div className="repo-row">
                    <span className="repo-k">Stack</span>
                    <span className="repo-v">
                      {repoInfo.detected_stack.length ? repoInfo.detected_stack.join(", ") : "Unknown"}
                    </span>
                  </div>
                  <div className="repo-row">
                    <span className="repo-k">Index</span>
                    <span className="repo-v">
                      {repoInfo.index_status.indexed
                        ? `Indexed (${repoInfo.index_status.chunk_count} chunks)`
                        : "Not indexed"}
                      {repoInfo.index_status.last_indexed_at
                        ? ` • ${new Date(repoInfo.index_status.last_indexed_at).toLocaleString()}`
                        : ""}
                    </span>
                  </div>
                  <div className="repo-actions">
                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={handleIndexRepo}
                      disabled={indexing || !repoInfo.exists || !repoInfo.readable}
                    >
                      {indexing ? "Indexing…" : "Index repo"}
                    </button>
                  </div>
                </div>
              )}
              {repoError && <div className="alert">{repoError}</div>}
            </div>
            <button type="submit" className="btn-primary" disabled={loading || !canRun}>
              {loading ? "Running pipeline…" : "Run DevMind"}
            </button>
            {error && <div className="alert">{error}</div>}
          </form>
        </section>

        <section className="card">
          <h2>Results</h2>
          <p className="card-sub">Agent outputs and review findings from the last run.</p>

          {!artifacts && !loading && (
            <div className="empty-state">
              <strong>No run yet</strong>
              Submit a task on the left to see indexer, architect, coder, reviewer, and doc output
              here.
            </div>
          )}

          {loading && (
            <div className="empty-state">
              <strong>Working…</strong>
              Orchestrator is running. This page will update when the pipeline finishes.
            </div>
          )}

          {artifacts && !loading && (
            <>
              <div className="task-meta">
                <span>
                  Task ID: <code className="task-id">{artifacts.task_id}</code>
                </span>
                <span className={`badge ${artifacts.status}`}>{artifacts.status}</span>
              </div>

              <div className="step-tabs" role="tablist" aria-label="Pipeline steps">
                {PIPELINE.map((key, i) => {
                  const out = artifacts.outputs[key] as AgentOutput | undefined;
                  if (!out) return null;
                  const status = out.status;
                  const shortLabel = key === "doc_agent" ? "Docs" : agentStepLabel(key);
                  return (
                    <button
                      key={key}
                      type="button"
                      role="tab"
                      aria-selected={activeStep === key}
                      id={`tab-${key}`}
                      className={stepTabClass(status, activeStep === key)}
                      onClick={() => setActiveStep(key)}
                    >
                      <span className="step-tab-order" aria-hidden>
                        {i + 1}
                      </span>
                      <span className="step-tab-label">{shortLabel}</span>
                      <span className={`step-tab-status badge ${status}`}>{status}</span>
                    </button>
                  );
                })}
              </div>
              <p className="step-panel-hint">
                One step at a time, full width — easier to read code and diffs.
              </p>

              {artifacts.findings.length > 0 && (
                <div className="findings">
                  <h3>Reviewer findings</h3>
                  <ul>
                    {artifacts.findings.map((f, i) => (
                      <li key={i}>
                        <strong style={{ color: "var(--text-primary)" }}>{f.severity}</strong>:{" "}
                        {f.message}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {(() => {
                const out = artifacts.outputs[activeStep] as AgentOutput | undefined;
                if (!out) return null;
                return (
                  <div
                    className="agent-panel"
                    role="tabpanel"
                    aria-labelledby={`tab-${activeStep}`}
                  >
                    <div className="agent-panel-header">
                      <span className="agent-panel-title">{agentStepLabel(activeStep)}</span>
                      <div className="agent-panel-meta">
                        {out.flags?.length ? (
                          <span className="agent-panel-flags">{out.flags.length} flag(s)</span>
                        ) : null}
                        <span className={badgeClass(out.status)}>{out.status}</span>
                      </div>
                    </div>
                    <div className="agent-panel-body">
                      <MarkdownOutput text={out.content || "—"} />
                      {activeStep === "coder" && readFileChanges(out).length > 0 && (
                        <div className="diff-block">
                          <h4>Changed files</h4>
                          {readFileChanges(out).map((change) => (
                            <details key={change.path} className="diff-item">
                              <summary>
                                <span>{change.path}</span>
                                <span className="diff-kind">{change.change_type}</span>
                              </summary>
                              <pre className="diff-pre">{change.diff || "(no textual diff)"}</pre>
                            </details>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })()}

              {artifacts.handoff && (
                <div className="handoff-block">
                  <h3>Coder handoff (JSON)</h3>
                  <pre>{JSON.stringify(artifacts.handoff, null, 2)}</pre>
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
