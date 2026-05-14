from app.agents.base import AgentResult
from app.vector_db import VectorStore


class RetrievalAgent:
    name = "retrieval-agent"

    def run(self, question: str, repo_id: str) -> AgentResult:
        chunks = VectorStore(repo_id).search(question, top_k=5)
        summary = "\n".join(
            f"- {chunk['path']}:{chunk['start_line']}-{chunk['end_line']} {chunk.get('symbol') or ''}".strip()
            for chunk in chunks
        )
        return AgentResult(
            name=self.name,
            output=f"Retrieved {len(chunks)} relevant chunks.\n{summary}",
            data={"chunks": chunks, "repo_id": repo_id, "question": question},
        )
