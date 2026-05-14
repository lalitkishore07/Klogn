from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from app.config import get_settings


@dataclass
class EvaluationRecord:
    repo_id: str
    question: str
    answer: str
    citations: list[dict]
    metrics: dict
    label: str | None = None
    hallucination_score: float = 0.0


class EvaluationStore:
    def __init__(self) -> None:
        self.root = get_settings().vector_store_dir / "_evaluation"
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "records.jsonl"

    def add(self, record: EvaluationRecord) -> None:
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")

    def all(self) -> list[EvaluationRecord]:
        if not self.path.exists():
            return []
        records: list[EvaluationRecord] = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                payload = json.loads(line)
                records.append(EvaluationRecord(**payload))
        return records

    def summary(self) -> dict:
        records = self.all()
        if not records:
            return {"count": 0, "metrics": {}, "labels": {}, "recent": []}
        latencies = [float(r.metrics.get("total_ms", 0) or 0) for r in records]
        retrieval = [float(r.metrics.get("retrieval_ms", 0) or 0) for r in records]
        generation = [float(r.metrics.get("generation_ms", 0) or 0) for r in records]
        tokens = [float(r.metrics.get("estimated_prompt_tokens", 0) or 0) for r in records]
        hallucinations = [float(r.hallucination_score) for r in records]
        labels = Counter(r.label or "unlabelled" for r in records)
        return {
            "count": len(records),
            "metrics": {
                "avg_total_ms": round(sum(latencies) / len(latencies), 2),
                "avg_retrieval_ms": round(sum(retrieval) / len(retrieval), 2),
                "avg_generation_ms": round(sum(generation) / len(generation), 2),
                "avg_prompt_tokens": round(sum(tokens) / len(tokens), 2),
                "avg_hallucination_score": round(sum(hallucinations) / len(hallucinations), 3),
            },
            "labels": dict(labels),
            "recent": [asdict(record) for record in records[-10:]],
        }


def estimate_hallucination_score(question: str, answer: str, citations: list[dict]) -> float:
    """Cheap local heuristic for dashboarding, not a formal eval."""
    if not answer.strip():
        return 1.0
    citation_weight = min(len(citations), 5) / 5
    length_penalty = min(len(answer.split()) / 250, 1.0)
    if "I don't know" in answer or "insufficient" in answer.lower():
        return max(0.05, 0.2 - citation_weight * 0.1)
    raw = 0.6 - citation_weight * 0.25 + length_penalty * 0.15
    question_terms = {term.lower() for term in question.split() if len(term) > 3}
    answer_terms = {term.lower() for term in answer.split() if len(term) > 3}
    overlap = len(question_terms & answer_terms) / max(len(question_terms), 1)
    raw -= overlap * 0.15
    return round(max(0.0, min(1.0, raw)), 3)
