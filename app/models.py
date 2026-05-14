from typing import Any
from pydantic import BaseModel, Field


class IngestRequest(BaseModel):
    repo_path: str = Field(..., description="Local repository path or GitHub URL when clone=true.")
    repo_id: str | None = Field(None, description="Stable id used for vector-store persistence.")
    clone: bool = Field(False, description="Clone a GitHub repository into repo_storage before ingestion.")


class AskRequest(BaseModel):
    question: str
    repo_id: str = "default"
    top_k: int | None = None
    stream: bool = False


class Citation(BaseModel):
    path: str
    file_name: str
    start_line: int
    end_line: int
    symbol: str | None = None
    score: float | None = None
    preview: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    metrics: dict[str, Any]


class IngestResponse(BaseModel):
    repo_id: str
    files_indexed: int
    chunks_indexed: int
    graph: dict[str, Any]
    bug_report: list[dict[str, Any]]


class AgentRequest(BaseModel):
    agent: str = Field(..., description="retrieval | explanation | debug | review")
    question: str
    repo_id: str = "default"


class AgentWorkflowRequest(BaseModel):
    workflow: str = Field(..., description="inspect | explain | debug | review")
    question: str
    repo_id: str = "default"


class EvaluationRecordRequest(BaseModel):
    repo_id: str
    question: str
    answer: str
    citations: list[dict[str, Any]] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    label: str | None = None
