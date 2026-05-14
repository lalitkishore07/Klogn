from __future__ import annotations

from dataclasses import dataclass


@dataclass
class EvaluationCase:
    question: str
    answer: str
    context: list[str]
    expected_answer: str | None = None


def to_deepeval_case(case: EvaluationCase) -> dict:
    """Return a shape that can be adapted to DeepEval LLMTestCase."""
    return {
        "input": case.question,
        "actual_output": case.answer,
        "retrieval_context": case.context,
        "expected_output": case.expected_answer,
    }


def faithfulness_prompt(case: EvaluationCase) -> str:
    joined_context = "\n\n".join(case.context)
    return (
        "Evaluate whether the answer is faithful to the retrieved code context.\n"
        f"Question: {case.question}\n"
        f"Answer: {case.answer}\n"
        f"Context:\n{joined_context}"
    )

