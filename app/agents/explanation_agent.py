from app.agents.base import AgentResult
from app.rag import RAGPipeline
from app.agents.retrieval_agent import RetrievalAgent


class ExplanationAgent:
    name = "explanation-agent"

    def run(self, question: str, repo_id: str) -> AgentResult:
        retrieved = RetrievalAgent().run(question, repo_id)
        result = RAGPipeline(repo_id).answer(question, top_k=5)
        data = {**result, "retrieved": retrieved.data}
        return AgentResult(name=self.name, output=result["answer"], data=data)
