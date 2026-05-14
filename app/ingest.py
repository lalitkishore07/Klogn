from __future__ import annotations

from pathlib import Path

from app.chunking import chunk_repository
from app.config import get_settings
from app.models import IngestRequest
from app.utils.bug_detector import detect_risks
from app.utils.file_loader import clone_repository, is_git_url, load_repository
from app.utils.graph import build_repository_graph
from app.vector_db import VectorStore


def ingest_repository(request: IngestRequest) -> dict:
    auto_clone = request.clone or is_git_url(request.repo_path)
    repo_path = clone_repository(request.repo_path, request.repo_id) if auto_clone else Path(request.repo_path)
    repo_id = request.repo_id or repo_path.resolve().name or "default"
    files = load_repository(repo_path)
    settings = get_settings()
    if not files:
        raise ValueError(
            f"No supported files were found in '{repo_path}'. "
            f"Allowed extensions: {sorted(settings.allowed_extensions)}"
        )
    chunks = chunk_repository(files)
    if not chunks:
        raise ValueError(
            f"No chunks were produced for indexing from {len(files)} files in '{repo_path}'. "
            f"This may mean the repository contains only unsupported or empty files. "
            f"Allowed extensions: {sorted(settings.allowed_extensions)}"
        )
    VectorStore(repo_id).build(chunks)
    graph = build_repository_graph(files)
    bug_report = detect_risks(files)
    return {
        "repo_id": repo_id,
        "files_indexed": len(files),
        "chunks_indexed": len(chunks),
        "graph": graph,
        "bug_report": bug_report,
    }
