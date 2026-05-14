from app.agents.base import AgentResult
from app.agents.retrieval_agent import RetrievalAgent
from app.rag import RAGPipeline


class ReviewAgent:
    name = "review-agent"

    def run(self, question: str, repo_id: str) -> AgentResult:
        prompt = f"Review the relevant code for maintainability, design risks, and correctness. User focus: {question}"
        retrieved = RetrievalAgent().run(prompt, repo_id)
        result = RAGPipeline(repo_id).answer(prompt, top_k=5)
        data = {**result, "retrieved": retrieved.data}
        return AgentResult(name=self.name, output=result["answer"], data=data)
