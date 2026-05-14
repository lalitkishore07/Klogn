"""DeepEval-ready evaluation hooks and local dashboard utilities."""

from app.evaluation.store import EvaluationRecord, EvaluationStore, estimate_hallucination_score

__all__ = ["EvaluationRecord", "EvaluationStore", "estimate_hallucination_score"]
