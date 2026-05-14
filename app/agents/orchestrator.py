from __future__ import annotations

from app.agents.base import AgentResult
from app.agents.debug_agent import DebugAgent
from app.agents.explanation_agent import ExplanationAgent
from app.agents.retrieval_agent import RetrievalAgent
from app.agents.review_agent import ReviewAgent


class AgentOrchestrator:
    def __init__(self) -> None:
        self.registry = {
            "retrieval": RetrievalAgent(),
            "explanation": ExplanationAgent(),
            "debug": DebugAgent(),
            "review": ReviewAgent(),
        }

    def run(self, agent: str, question: str, repo_id: str) -> AgentResult:
        normalized = agent.strip().lower()
        if normalized not in self.registry:
            raise ValueError(f"Unknown agent: {agent}")
        return self.registry[normalized].run(question, repo_id)

    def workflow(self, workflow: str, question: str, repo_id: str) -> dict:
        normalized = workflow.strip().lower()
        if normalized == "inspect":
            retrieval = self.run("retrieval", question, repo_id)
            explanation = self.run("explanation", question, repo_id)
            return {"workflow": normalized, "steps": [retrieval.data, explanation.data], "final": explanation.output}
        if normalized == "explain":
            return self.run("explanation", question, repo_id).data
        if normalized == "debug":
            return self.run("debug", question, repo_id).data
        if normalized == "review":
            return self.run("review", question, repo_id).data
        raise ValueError(f"Unknown workflow: {workflow}")

