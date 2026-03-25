from __future__ import annotations

import difflib
import json
import re
from pathlib import Path
from typing import Any

from backend.agents.base import BaseAgent
from backend.connectors.openrouter.client import OpenRouterClient
from backend.contracts import AgentOutput, AgentStatus, HandoffContract, TaskSpec


class CoderAgent(BaseAgent):
    name = "coder"

    def __init__(self, llm: OpenRouterClient) -> None:
        self.llm = llm

    @staticmethod
    def _extract_json_payload(text: str) -> dict[str, Any]:
        code_fence = re.search(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
        if code_fence:
            try:
                return json.loads(code_fence.group(1))
            except json.JSONDecodeError:
                pass

        first = text.find("{")
        last = text.rfind("}")
        if first != -1 and last != -1 and last > first:
            candidate = text[first : last + 1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                return {}
        return {}

    @staticmethod
    def _safe_target_path(repo_root: Path, relative_path: str) -> Path:
        rel = Path(relative_path.strip().replace("\\", "/"))
        target = (repo_root / rel).resolve()
        if repo_root not in [target, *target.parents]:
            raise ValueError(f"Unsafe file path outside repo: {relative_path}")
        return target

    @staticmethod
    def _make_diff(path: str, old_content: str, new_content: str) -> str:
        return "\n".join(
            difflib.unified_diff(
                old_content.splitlines(),
                new_content.splitlines(),
                fromfile=f"a/{path}",
                tofile=f"b/{path}",
                lineterm="",
            )
        )

    def _apply_file_writes(
        self, repo_root: Path, payload: dict[str, Any]
    ) -> tuple[list[str], list[str], list[dict[str, Any]]]:
        writes = payload.get("file_writes", [])
        if not isinstance(writes, list):
            return [], [], []

        files_modified: list[str] = []
        files_created: list[str] = []
        file_changes: list[dict[str, Any]] = []

        for item in writes:
            if not isinstance(item, dict):
                continue
            file_path = item.get("path")
            content = item.get("content")
            if not isinstance(file_path, str) or not isinstance(content, str):
                continue

            target = self._safe_target_path(repo_root, file_path)
            existed = target.exists()
            old_content = target.read_text(encoding="utf-8") if existed else ""
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")

            rel_path = str(target.relative_to(repo_root)).replace("\\", "/")
            if existed:
                files_modified.append(rel_path)
            else:
                files_created.append(rel_path)

            file_changes.append(
                {
                    "path": rel_path,
                    "change_type": "modified" if existed else "created",
                    "diff": self._make_diff(rel_path, old_content, content),
                }
            )

        return files_modified, files_created, file_changes

    async def run(self, task: TaskSpec, **kwargs) -> AgentOutput:
        architecture_notes = kwargs.get("architecture_notes", "")
        retrieved_chunks = kwargs.get("retrieved_chunks", [])
        system_prompt = (
            "You are DevMind Coder Agent. Follow existing project patterns, "
            "make minimal scoped changes, include tests, and return a JSON object only.\n"
            "Schema:\n"
            "{\n"
            '  "summary": "string",\n'
            '  "file_writes": [{"path": "relative/path.ext", "content": "full file content"}],\n'
            '  "handoff": {\n'
            '    "agent": "coder", "status": "complete", "files_modified": [], "files_created": [],\n'
            '    "needs_review": true, "review_priority": "medium", "needs_docs": true, "doc_targets": [], "flags": []\n'
            "  }\n"
            "}"
        )
        user_prompt = (
            f"Task:\n{task.prompt}\n\n"
            f"Architecture notes:\n{architecture_notes}\n\n"
            f"Retrieved chunks count: {len(retrieved_chunks)}"
        )
        output = await self.llm.complete(system_prompt=system_prompt, user_prompt=user_prompt)
        payload = self._extract_json_payload(output)
        repo_root = Path(task.repo_path).resolve()
        files_modified, files_created, file_changes = self._apply_file_writes(repo_root, payload)

        parsed_handoff = payload.get("handoff", {})
        if not isinstance(parsed_handoff, dict):
            parsed_handoff = {}
        parsed_handoff["files_modified"] = files_modified
        parsed_handoff["files_created"] = files_created
        if files_created or files_modified:
            parsed_handoff["doc_targets"] = sorted(set(files_created + files_modified))

        handoff = HandoffContract.model_validate(
            parsed_handoff
            if parsed_handoff
            else HandoffContract(
                files_modified=files_modified,
                files_created=files_created,
                flags=["mvp_generated_output"],
            ).model_dump()
        )

        summary = payload.get("summary") if isinstance(payload.get("summary"), str) else output
        return AgentOutput(
            agent=self.name,
            status=AgentStatus.COMPLETE,
            content=summary,
            files_modified=files_modified,
            files_created=files_created,
            raw={
                "handoff": json.loads(handoff.model_dump_json()),
                "file_changes": file_changes,
                "raw_model_output": output,
            },
        )
