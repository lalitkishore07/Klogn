from __future__ import annotations

import time

from app.config import get_settings
from app.llm import OllamaClient
from app.models import Citation
from app.vector_db import VectorStore

try:
    from langchain_core.prompts import PromptTemplate
except ImportError:  # Keeps lightweight tests usable before requirements are installed.
    PromptTemplate = None


SYSTEM_PROMPT = """You are a local AI codebase assistant.
Answer only from the retrieved code context. If the context is insufficient, say what is missing.
Be precise, cite files and functions, and explain logic like a senior engineer reviewing a repository."""

RAG_TEMPLATE = """{system_prompt}

Question:
{question}

Retrieved code context:

{context}

Answer:"""


class RAGPipeline:
    def __init__(self, repo_id: str):
        self.repo_id = repo_id
        self.settings = get_settings()
        self.vector_store = VectorStore(repo_id)
        self.llm = OllamaClient()

    def answer(self, question: str, top_k: int | None = None) -> dict:
        start = time.perf_counter()
        payload = self._prepare(question, top_k=top_k)
        generation_start = time.perf_counter()
        answer, model = self.llm.generate(payload["prompt"])
        generation_ms = (time.perf_counter() - generation_start) * 1000
        return {
            "answer": answer,
            "citations": payload["citations"],
            "metrics": {
                "repo_id": self.repo_id,
                "model": model,
                "retrieval_ms": payload["retrieval_ms"],
                "generation_ms": round(generation_ms, 2),
                "total_ms": round((time.perf_counter() - start) * 1000, 2),
                "estimated_prompt_tokens": payload["estimated_prompt_tokens"],
                "chunks_used": payload["chunks_used"],
            },
        }

    def stream_answer(self, question: str, top_k: int | None = None, prepared: dict | None = None):
        payload = prepared or self._prepare(question, top_k=top_k)
        for token in self.llm.stream(payload["prompt"]):
            yield token

    def prepare_stream(self, question: str, top_k: int | None = None) -> dict:
        payload = self._prepare(question, top_k=top_k)
        return {
            "repo_id": self.repo_id,
            "model": self.settings.ollama_model,
            "prompt": payload["prompt"],
            "citations": [citation.model_dump() for citation in payload["citations"]],
            "metrics": {
                "repo_id": self.repo_id,
                "retrieval_ms": payload["retrieval_ms"],
                "estimated_prompt_tokens": payload["estimated_prompt_tokens"],
                "chunks_used": payload["chunks_used"],
            },
        }

    def _prepare(self, question: str, top_k: int | None = None) -> dict:
        retrieval_start = time.perf_counter()
        chunks = self.vector_store.search(question, top_k=top_k)
        retrieval_ms = round((time.perf_counter() - retrieval_start) * 1000, 2)
        prompt = self._build_prompt(question, chunks)
        citations = [self._citation(chunk) for chunk in chunks]
        return {
            "prompt": prompt,
            "citations": citations,
            "retrieval_ms": retrieval_ms,
            "estimated_prompt_tokens": max(len(prompt) // 4, 1),
            "chunks_used": len(chunks),
        }

    def _build_prompt(self, question: str, chunks: list[dict]) -> str:
        context_blocks = []
        for idx, chunk in enumerate(chunks, start=1):
            context_blocks.append(
                f"[{idx}] {chunk['path']}:{chunk['start_line']}-{chunk['end_line']} "
                f"symbol={chunk.get('symbol')}\n{chunk['text']}"
            )
        context = "\n\n---\n\n".join(context_blocks)
        if PromptTemplate is not None:
            template = PromptTemplate.from_template(RAG_TEMPLATE)
            return template.format(system_prompt=SYSTEM_PROMPT, question=question, context=context)
        return RAG_TEMPLATE.format(system_prompt=SYSTEM_PROMPT, question=question, context=context)

    def _citation(self, chunk: dict) -> Citation:
        preview = chunk["text"].strip().replace("\n", " ")
        return Citation(
            path=chunk["path"],
            file_name=chunk["file_name"],
            start_line=chunk["start_line"],
            end_line=chunk["end_line"],
            symbol=chunk.get("symbol"),
            score=chunk.get("score"),
            preview=preview[:360],
        )
