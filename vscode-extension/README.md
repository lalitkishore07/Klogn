# VS Code Integration

This folder contains a lightweight VS Code extension for klogn.

## What It Does

- Opens a chat-like panel inside VS Code
- Sends questions to the local FastAPI backend
- Ingests the current workspace into the local index
- Clones and ingests a pasted GitHub repository URL
- Streams answers into the panel as they generate
- Prefills a question from the current selection
- Shows backend health inside the panel
- Opens the local evaluation dashboard from VS Code

## Setup

1. Open `vscode-extension/` in VS Code.
2. Run the backend from the project root:

```bash
uvicorn app.main:app --reload
```

3. Install the extension in VS Code or run it in extension development mode.

## Commands

- `klogn: Open Chat`
- `klogn: Ingest Workspace`
- `klogn: Explain Selection`

## Configuration

- `localCodebaseAssistant.apiBaseUrl`
- `localCodebaseAssistant.defaultRepoId`

## Notes

This is intentionally local-first. It talks to the same backend that powers the API and CLI, so the editor experience stays aligned with the rest of the project.
