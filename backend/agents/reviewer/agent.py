from __future__ import annotations

from backend.agents.base import BaseAgent
from backend.contracts import AgentOutput, AgentStatus, TaskSpec


class ReviewerAgent(BaseAgent):
    name = "reviewer"

    async def run(self, task: TaskSpec, **kwargs) -> AgentOutput:
        coder_output = kwargs.get("coder_output", "")
        findings = []
        if not coder_output.strip():
            findings.append("empty_coder_output")
        if "TODO" in coder_output:
            findings.append("contains_todo_placeholder")

        status = AgentStatus.COMPLETE if not findings else AgentStatus.FAILED
        content = "Reviewer passed" if not findings else f"Reviewer failed: {', '.join(findings)}"
        return AgentOutput(
            agent=self.name,
            status=status,
            content=content,
            flags=findings,
            raw={"findings": findings},
        )
