# klogn

A production-style local AI developer assistant for indexing source repositories, retrieving semantically relevant code, and answering codebase questions with local Ollama models.

It is designed as a compact portfolio-grade version of tools like Cursor, Cody, Copilot Workspace, and Devin-style code understanding systems, without OpenAI, Gemini, or any external LLM API dependency.

## Architecture

![klogn Architecture Diagram](docs/architecture.png)

```text
Codebase
  |
  v
File Loader -> AST / semantic chunking -> sentence-transformers embeddings
  |                                            |
  v                                            v
Repo graph + risk scanner                 FAISS vector store
                                               |
                                               v
Developer question -> Retriever -> RAG prompt -> Ollama local LLM
                                               |
                                               v
                                      FastAPI / CLI response
                                      + citations + metrics
```

## Features

- Local-first RAG pipeline using `sentence-transformers/all-MiniLM-L6-v2`, FAISS, and Ollama.
- Supports `.py`, `.js`, `.ts`, `.java`, and `.cpp` repositories.
- AST-aware Python chunking plus symbol extraction for JavaScript, TypeScript, Java, and C++.
- Source citations with file path, symbol, line range, similarity score, and code preview.
- Repository graph extraction for Python imports, functions, and classes.
- Autonomous risk scan for suspicious patterns, large functions, broad exception handling, syntax errors, and possible dead code.
- GitHub URL auto-cloning during ingest so a pasted repo link can be cloned and indexed immediately.
- Modular agent layer for retrieval, explanation, debugging, review, and workflow orchestration.
- Monitoring layer with request counters, latency tracking, and structured logging.
- DeepEval-ready adapter and a live evaluation dashboard for latency, retrieval quality, and heuristic hallucination tracking.
- Docker and Docker Compose support with an Ollama service.
- Terminal UI for quick local usage.
- VS Code extension with chat, streaming answers, workspace ingest, GitHub cloning, and selection-based questions.
- Standalone desktop window that feels closer to a local Codex-style app.

## Project Structure

```text
app/
  main.py                  FastAPI app and routes
  ingest.py                Repository ingestion orchestration
  rag.py                   Retrieval-augmented generation pipeline
  vector_db.py             FAISS persistence and semantic search
  chunking.py              AST-aware and overlap-based chunking
  llm.py                   Ollama client with fallback models
  cli.py                   Terminal interface
  agents/                  Future multi-agent expansion layer
  utils/                   File loading, graphing, risk detection
  monitoring/              Metrics and logging
  evaluation/              DeepEval-ready adapter
vscode-extension/          VS Code UI integration
app/desktop.py             Standalone desktop chat window
repo_storage/              Optional cloned repositories
vector_store/              Persisted FAISS indexes and metadata
tests/                     Focused tests
```

## Setup

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Install and run Ollama, then pull at least one local model:

```bash
ollama pull deepseek-coder
ollama pull codellama
ollama pull mistral
ollama serve
```

Start the API:

```bash
uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000/docs
http://localhost:8000/ui
http://localhost:8000/evaluation/dashboard
```

## Docker Usage

Build and run the API container:

```bash
docker build -t local-codebase-assistant .
docker run -p 8000:8000 -v ./repo_storage:/app/repo_storage -v ./vector_store:/app/vector_store local-codebase-assistant
```

Run the full stack with Ollama:

```bash
docker compose up --build
```

After the Ollama container starts, pull the model inside it:

```bash
docker exec -it local-codebase-assistant-ollama ollama pull deepseek-coder
```

## API Examples

Health check:

```bash
curl http://localhost:8000/health
```

Ingest a local repository:

```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d "{\"repo_path\":\"D:/AI/CodeBaseAssistant\",\"repo_id\":\"assistant\"}"
```

Ask a question:

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d "{\"repo_id\":\"assistant\",\"question\":\"Where is FastAPI initialized and what endpoints exist?\"}"
```

Stream an answer:

```bash
curl -N -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d "{\"repo_id\":\"assistant\",\"question\":\"Explain the RAG pipeline\",\"stream\":true}"
```

Clone and ingest a GitHub repository:

```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d "{\"repo_path\":\"https://github.com/owner/repo\",\"repo_id\":\"repo\",\"clone\":true}"
```

Run an agent workflow:

```bash
curl -X POST http://localhost:8000/agents/workflow \
  -H "Content-Type: application/json" \
  -d "{\"workflow\":\"inspect\",\"repo_id\":\"assistant\",\"question\":\"Explain the authentication flow\"}"
```

## Terminal UI

```bash
python -m app.cli ingest D:/AI/CodeBaseAssistant --repo-id assistant
python -m app.cli ask "Explain the repository architecture" --repo-id assistant
python -m app.cli desktop
```

## Web UI

Open the browser UI with:

```bash
http://localhost:8000/ui
```

It opens a full-screen React interface with:

- glassmorphism layout
- workspace and GitHub ingest controls
- streaming chat
- sticky composer
- code block rendering
- evaluation-aware status indicators

The desktop client still exists, but the browser UI is now the main production-style experience.

## VS Code Integration

The `vscode-extension/` folder contains a local VS Code extension that talks to the same FastAPI backend.

It gives you:

- a chat panel inside VS Code
- a command to ingest the current workspace
- a command to clone and ingest a GitHub repository
- a command to explain the selected code
- streamed answers in the chat panel
- backend health feedback in the editor
- a shortcut to the evaluation dashboard

Run the backend first, then open `vscode-extension/` in VS Code and load it as an extension development project.

## Example Questions

- What does this repository do?
- Explain the authentication flow.
- Which files initialize FastAPI?
- Trace the API request flow.
- Which files are likely responsible for login?
- Explain dependencies between modules.
- Identify risky functions or likely bugs.

## Screenshots

Add your own screenshots after running locally:

- FastAPI Swagger UI at `http://localhost:8000/docs`
- `/ask` response with citations
- Terminal UI output
- Docker Compose logs showing API and Ollama services

## System Design Notes

The assistant separates ingestion from question answering. Ingestion scans files, creates chunks, embeds them locally, writes a FAISS index, extracts a repository graph, and runs static risk checks. Question answering loads the persisted index, retrieves top-k relevant chunks, constructs a grounded prompt, and calls Ollama using `deepseek-coder` first with `codellama` and `mistral` as fallbacks.

The agent layer is intentionally thin today. It creates clean expansion points for specialized workflows such as retrieval-only analysis, bug investigation, architecture explanation, and code review. This keeps the current project practical while making future multi-agent orchestration straightforward.

## DeepEval Integration

`app/evaluation/deepeval_adapter.py` exposes a lightweight structure that can be converted into DeepEval test cases:

```python
from app.evaluation.deepeval_adapter import EvaluationCase, to_deepeval_case

case = EvaluationCase(
    question="Where is FastAPI initialized?",
    answer="FastAPI is initialized in app/main.py.",
    context=["app/main.py: app = FastAPI(...)"],
)
payload = to_deepeval_case(case)
```

This is ready for faithfulness, relevance, contextual precision, and hallucination checks.

## Roadmap

- Add tree-sitter parsers for JavaScript, TypeScript, Java, and C++ symbol-aware chunking.
- Expand the evaluation dashboard with charts, labels, and model comparisons.
- Add persistent chat memory per repository.
- Add automatic background indexing when repository files change.
- Add multi-agent planner for explain, debug, review, and refactor tasks.
- Add richer dependency graph visualization.
- Add configurable embedding and reranking models.
