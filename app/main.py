from __future__ import annotations

import json
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.agents import AgentOrchestrator
from app.ingest import ingest_repository
from app.evaluation.store import EvaluationRecord, EvaluationStore, estimate_hallucination_score
from app.models import (
    AgentRequest,
    AgentWorkflowRequest,
    AskRequest,
    AskResponse,
    EvaluationRecordRequest,
    IngestRequest,
    IngestResponse,
)
from app.monitoring.metrics import metrics
from app.rag import RAGPipeline
from app.web_ui import get_evaluation_dashboard_html, get_repo_hub_html


WEB_UI_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"

settings = get_settings()
app = FastAPI(title=settings.app_name, version="1.0.0")
agents = AgentOrchestrator()
evaluation_store = EvaluationStore()


@app.get("/")
def root(request: Request):
    accept = request.headers.get("accept", "")
    if "text/html" in accept:
        return RedirectResponse(url="/ui/", status_code=302)
    return {
        "name": settings.app_name,
        "status": "online",
        "docs": "/docs",
        "ui": "/ui/",
        "repos": "/repos",
        "evaluation_dashboard": "/evaluation/dashboard",
        "local_llm": settings.ollama_model,
    }


@app.get("/repos", response_class=HTMLResponse)
def repos() -> str:
    return get_repo_hub_html(settings.app_name)


@app.get("/health")
def health() -> dict:
    snapshot = metrics.snapshot()
    snapshot["evaluation"] = evaluation_store.summary()
    return {"status": "healthy", "metrics": snapshot}


@app.get("/evaluation/dashboard", response_class=HTMLResponse)
def evaluation_dashboard() -> str:
    return get_evaluation_dashboard_html(evaluation_store.summary(), settings.app_name)


@app.get("/evaluation/summary")
def evaluation_summary() -> dict:
    return evaluation_store.summary()


@app.post("/ingest", response_model=IngestResponse)
def ingest(request: IngestRequest) -> dict:
    metrics.increment("http.request")
    with metrics.track_latency("ingest"):
        try:
            return ingest_repository(request)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    metrics.increment("http.request")
    if request.stream:
        pipeline = RAGPipeline(request.repo_id)
        prepared = pipeline.prepare_stream(request.question, request.top_k)
        return StreamingResponse(
            pipeline.stream_answer(request.question, request.top_k, prepared=prepared),
            media_type="text/plain",
        )
    with metrics.track_latency("ask"):
        try:
            result = RAGPipeline(request.repo_id).answer(request.question, request.top_k)
            hallucination_score = estimate_hallucination_score(
                request.question, result["answer"], [citation.model_dump() for citation in result["citations"]]
            )
            evaluation_store.add(
                EvaluationRecord(
                    repo_id=request.repo_id,
                    question=request.question,
                    answer=result["answer"],
                    citations=[citation.model_dump() for citation in result["citations"]],
                    metrics=result["metrics"],
                    hallucination_score=hallucination_score,
                )
            )
            return result
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/ask/stream")
def ask_stream(request: AskRequest):
    metrics.increment("http.request")
    pipeline = RAGPipeline(request.repo_id)

    def event_stream():
        prepared = None
        start_time = time.perf_counter()
        try:
            prepared = pipeline.prepare_stream(request.question, request.top_k)
            yield f"event: metadata\ndata: {json.dumps(prepared, ensure_ascii=False)}\n\n"
            answer_parts = []
            generation_start = time.perf_counter()
            for token in pipeline.stream_answer(request.question, request.top_k, prepared=prepared):
                answer_parts.append(token)
                yield f"event: token\ndata: {json.dumps({'text': token}, ensure_ascii=False)}\n\n"
            done_payload = {
                "answer": "".join(answer_parts),
                "metrics": {
                    **prepared["metrics"],
                    "generation_ms": round((time.perf_counter() - generation_start) * 1000, 2),
                    "total_ms": round((time.perf_counter() - start_time) * 1000, 2),
                },
                "model": prepared["model"],
                "citations": prepared["citations"],
            }
            evaluation_store.add(
                EvaluationRecord(
                    repo_id=request.repo_id,
                    question=request.question,
                    answer=done_payload["answer"],
                    citations=done_payload["citations"],
                    metrics=done_payload["metrics"],
                    hallucination_score=estimate_hallucination_score(
                        request.question, done_payload["answer"], done_payload["citations"]
                    ),
                )
            )
            yield f"event: done\ndata: {json.dumps(done_payload, ensure_ascii=False)}\n\n"
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'error': str(exc)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.post("/agents/run")
def run_agent(request: AgentRequest) -> dict:
    metrics.increment("http.request")
    with metrics.track_latency("agent.run"):
        try:
            result = agents.run(request.agent, request.question, request.repo_id)
            return {"name": result.name, "output": result.output, "data": result.data}
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/agents/workflow")
def run_workflow(request: AgentWorkflowRequest) -> dict:
    metrics.increment("http.request")
    with metrics.track_latency("agent.workflow"):
        try:
            return agents.workflow(request.workflow, request.question, request.repo_id)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/evaluation/record")
def record_evaluation(request: EvaluationRecordRequest) -> dict:
    metrics.increment("http.request")
    hallucination_score = estimate_hallucination_score(request.question, request.answer, request.citations)
    evaluation_store.add(
        EvaluationRecord(
            repo_id=request.repo_id,
            question=request.question,
            answer=request.answer,
            citations=request.citations,
            metrics=request.metrics,
            label=request.label,
            hallucination_score=hallucination_score,
        )
    )
    return {"ok": True, "hallucination_score": hallucination_score}


if WEB_UI_DIST.is_dir():
    app.mount("/ui", StaticFiles(directory=str(WEB_UI_DIST), html=True), name="web_ui")
else:

    @app.get("/ui")
    @app.get("/ui/")
    def web_ui_missing() -> HTMLResponse:
        return HTMLResponse(
            content=(
                "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\" />"
                "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />"
                "<title>Web UI not built</title></head>"
                "<body style=\"margin:0;font-family:system-ui,Segoe UI,Roboto,sans-serif;"
                "background:#070B14;color:#e5eef9;padding:28px;line-height:1.6\">"
                "<div style=\"max-width:720px;margin:0 auto;border:1px solid rgba(255,255,255,0.12);"
                "border-radius:16px;padding:20px;background:rgba(255,255,255,0.04)\">"
                "<h1 style=\"margin:0 0 10px;font-size:22px\">Web UI bundle not found</h1>"
                "<p>Build the Vite app, then restart the API:</p>"
                "<pre style=\"background:#0b1020;padding:14px;border-radius:12px;overflow:auto\">"
                "cd frontend\nnpm install\nnpm run build\nuvicorn app.main:app --reload"
                "</pre></div></body></html>"
            ),
            status_code=503,
        )
