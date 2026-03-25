from __future__ import annotations

from abc import ABC, abstractmethod

from backend.contracts import AgentOutput, TaskSpec


class BaseAgent(ABC):
    name: str

    @abstractmethod
    async def run(self, task: TaskSpec, **kwargs) -> AgentOutput:
        raise NotImplementedError
