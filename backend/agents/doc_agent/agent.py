from __future__ import annotations

from backend.agents.base import BaseAgent
from backend.contracts import AgentOutput, AgentStatus, TaskSpec


class DocAgent(BaseAgent):
    name = "doc_agent"

    async def run(self, task: TaskSpec, **kwargs) -> AgentOutput:
        coder_output = kwargs.get("coder_output", "")
        summary = (
            "Docs/Changelog draft:\n"
            f"- Task: {task.title}\n"
            "- Generated code artifact available\n"
            f"- Output preview length: {len(coder_output)} chars"
        )
        return AgentOutput(agent=self.name, status=AgentStatus.COMPLETE, content=summary)
