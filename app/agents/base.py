from dataclasses import dataclass
from typing import Protocol


@dataclass
class AgentResult:
    name: str
    output: str
    data: dict


class BaseAgent(Protocol):
    name: str

    def run(self, question: str, repo_id: str) -> AgentResult:
        ...

