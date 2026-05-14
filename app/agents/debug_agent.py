from app.agents.base import AgentResult
from app.agents.retrieval_agent import RetrievalAgent
from app.rag import RAGPipeline


class DebugAgent:
    name = "debug-agent"

    def run(self, question: str, repo_id: str) -> AgentResult:
        prompt = f"Find likely bugs, risky logic, missing error handling, and test gaps related to: {question}"
        retrieved = RetrievalAgent().run(prompt, repo_id)
        result = RAGPipeline(repo_id).answer(prompt, top_k=5)
        data = {**result, "retrieved": retrieved.data}
        return AgentResult(name=self.name, output=result["answer"], data=data)
