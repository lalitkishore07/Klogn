const vscode = require("vscode");

function activate(context) {
  const output = vscode.window.createOutputChannel("klogn");
  const panelState = { panel: null };

  const openChat = vscode.commands.registerCommand("localCodebaseAssistant.openChat", async () => {
    panelState.panel = panelState.panel || createPanel(context, output, panelState);
    panelState.panel.reveal(vscode.ViewColumn.Beside);
  });

  const ingestWorkspace = vscode.commands.registerCommand("localCodebaseAssistant.ingestWorkspace", async () => {
    const folder = vscode.workspace.workspaceFolders?.[0];
    if (!folder) {
      vscode.window.showWarningMessage("Open a workspace folder first.");
      return;
    }
    const apiBaseUrl = getApiBaseUrl();
    const repoId = getDefaultRepoId(folder);
    const response = await ingestRepository(apiBaseUrl, {
      repo_path: folder.uri.fsPath,
      repo_id: repoId,
      clone: false,
    });
    output.appendLine(`Ingested ${repoId}: ${JSON.stringify(response)}`);
    vscode.window.showInformationMessage(`Indexed workspace as "${repoId}".`);
    panelState.panel = panelState.panel || createPanel(context, output, panelState);
    panelState.panel.webview.postMessage({ type: "ingestComplete", data: response });
  });

  const ingestGithubRepo = vscode.commands.registerCommand("localCodebaseAssistant.ingestGithubRepo", async () => {
    const repoUrl = await vscode.window.showInputBox({
      title: "Clone and ingest a GitHub repository",
      prompt: "Paste a GitHub repository URL",
      placeHolder: "https://github.com/owner/repo",
    });
    if (!repoUrl) {
      return;
    }
    const repoId = await vscode.window.showInputBox({
      title: "Repository id",
      prompt: "Optional local repo id",
      placeHolder: "repo-name",
    });
    const apiBaseUrl = getApiBaseUrl();
    const response = await ingestRepository(apiBaseUrl, {
      repo_path: repoUrl,
      repo_id: repoId || undefined,
      clone: true,
    });
    output.appendLine(`Cloned and ingested ${repoUrl}: ${JSON.stringify(response)}`);
    vscode.window.showInformationMessage(`Cloned and indexed "${response.repo_id}".`);
    panelState.panel = panelState.panel || createPanel(context, output, panelState);
    panelState.panel.webview.postMessage({ type: "ingestComplete", data: response });
  });

  const explainSelection = vscode.commands.registerCommand("localCodebaseAssistant.explainSelection", async () => {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
      vscode.window.showWarningMessage("Open a file and select some code first.");
      return;
    }
    const selected = editor.document.getText(editor.selection).trim();
    if (!selected) {
      vscode.window.showWarningMessage("Select some code to explain.");
      return;
    }
    panelState.panel = panelState.panel || createPanel(context, output, panelState);
    panelState.panel.reveal(vscode.ViewColumn.Beside);
    panelState.panel.webview.postMessage({
      type: "prefillQuestion",
      question: `Explain this code:\n\n${selected}`,
    });
  });

  const openDashboard = vscode.commands.registerCommand("localCodebaseAssistant.openDashboard", async () => {
    const apiBaseUrl = getApiBaseUrl();
    await vscode.env.openExternal(vscode.Uri.parse(`${apiBaseUrl}/evaluation/dashboard`));
  });

  context.subscriptions.push(
    openChat,
    ingestWorkspace,
    ingestGithubRepo,
    explainSelection,
    openDashboard,
    output
  );
}

function createPanel(context, output, panelState) {
  const panel = vscode.window.createWebviewPanel(
    "localCodebaseAssistant",
    "klogn",
    vscode.ViewColumn.Beside,
    {
      enableScripts: true,
      retainContextWhenHidden: true,
    }
  );
  panel.webview.html = getHtml(panel.webview, context.extensionUri);
  panel.webview.onDidReceiveMessage(async (message) => {
    if (message.type === "ask") {
      await handleAsk(panel.webview, message.question, output, message.apiBaseUrl);
    }
    if (message.type === "checkHealth") {
      await handleHealth(panel.webview, output, message.apiBaseUrl);
    }
    if (message.type === "ingestWorkspace") {
      await handleIngest(panel.webview, output, message.apiBaseUrl);
    }
    if (message.type === "ingestGithubRepo") {
      await handleGithubIngest(panel.webview, message.repoUrl, message.repoId, output, message.apiBaseUrl);
    }
    if (message.type === "openDashboard") {
      const apiBaseUrl = message.apiBaseUrl || getApiBaseUrl();
      await vscode.env.openExternal(vscode.Uri.parse(`${apiBaseUrl}/evaluation/dashboard`));
    }
  });
  panel.onDidDispose(() => {
    panelState.panel = null;
  });
  handleHealth(panel.webview, output);
  return panel;
}

async function handleIngest(webview, output, overrideApiBaseUrl) {
  const folder = vscode.workspace.workspaceFolders?.[0];
  if (!folder) {
    webview.postMessage({ type: "error", text: "Open a workspace folder first." });
    return;
  }
  const apiBaseUrl = overrideApiBaseUrl || getApiBaseUrl();
  const repoId = getDefaultRepoId(folder);
  webview.postMessage({ type: "status", text: "Indexing workspace locally..." });
  try {
    const response = await ingestRepository(apiBaseUrl, {
      repo_path: folder.uri.fsPath,
      repo_id: repoId,
      clone: false,
    });
    output.appendLine(`Ingested ${repoId}: ${JSON.stringify(response)}`);
    webview.postMessage({ type: "ingestComplete", data: response });
  } catch (error) {
    webview.postMessage({ type: "error", text: String(error.message || error) });
  }
}

async function handleGithubIngest(webview, repoUrl, repoId, output, overrideApiBaseUrl) {
  if (!repoUrl) {
    webview.postMessage({ type: "error", text: "Paste a GitHub URL first." });
    return;
  }
  const apiBaseUrl = overrideApiBaseUrl || getApiBaseUrl();
  webview.postMessage({ type: "status", text: "Cloning and indexing repository..." });
  try {
    const response = await ingestRepository(apiBaseUrl, {
      repo_path: repoUrl,
      repo_id: repoId || undefined,
      clone: true,
    });
    output.appendLine(`Ingested ${response.repo_id}: ${JSON.stringify(response)}`);
    webview.postMessage({ type: "ingestComplete", data: response });
  } catch (error) {
    webview.postMessage({ type: "error", text: String(error.message || error) });
  }
}

async function handleAsk(webview, question, output, overrideApiBaseUrl) {
  const folder = vscode.workspace.workspaceFolders?.[0];
  const repoId = getDefaultRepoId(folder);
  const apiBaseUrl = overrideApiBaseUrl || getApiBaseUrl();
  webview.postMessage({ type: "status", text: "Thinking locally..." });
  try {
    await streamAnswer(webview, apiBaseUrl, {
      repo_id: repoId,
      question,
      stream: true,
    });
    output.appendLine(`Q: ${question}`);
  } catch (error) {
    webview.postMessage({ type: "error", text: String(error.message || error) });
  }
}

async function streamAnswer(webview, apiBaseUrl, payload) {
  const response = await fetch(`${apiBaseUrl}/ask/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok || !response.body) {
    const detail = await safeText(response);
    throw new Error(`POST /ask/stream failed: ${response.status} ${detail}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let eventName = "message";
  let dataLines = [];
  let receivedToken = false;

  const flush = () => {
    if (!dataLines.length) {
      eventName = "message";
      return;
    }
    const payloadText = dataLines.join("\n");
    let parsed;
    try {
      parsed = JSON.parse(payloadText);
    } catch {
      parsed = { raw: payloadText };
    }
    if (eventName === "metadata") {
      webview.postMessage({ type: "streamMeta", data: parsed });
    } else if (eventName === "token") {
      webview.postMessage({ type: "streamToken", text: parsed.text || "" });
      receivedToken = true;
    } else if (eventName === "done") {
      webview.postMessage({ type: "streamDone", data: parsed });
    } else if (eventName === "error") {
      webview.postMessage({ type: "error", text: parsed.error || "Unknown stream error" });
    }
    dataLines = [];
    eventName = "message";
  };

  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
    let newlineIndex;
    while ((newlineIndex = buffer.indexOf("\n")) !== -1) {
      const rawLine = buffer.slice(0, newlineIndex).replace(/\r$/, "");
      buffer = buffer.slice(newlineIndex + 1);
      if (!rawLine) {
        flush();
        continue;
      }
      if (rawLine.startsWith("event:")) {
        eventName = rawLine.slice(6).trim() || "message";
      } else if (rawLine.startsWith("data:")) {
        dataLines.push(rawLine.slice(5).trimStart());
      }
    }
    if (done) {
      flush();
      break;
    }
  }
  if (!receivedToken) {
    webview.postMessage({ type: "status", text: "Answer ready." });
  }
}

async function handleHealth(webview, output, overrideApiBaseUrl) {
  const apiBaseUrl = overrideApiBaseUrl || getApiBaseUrl();
  try {
    const response = await getJson(`${apiBaseUrl}/health`);
    webview.postMessage({ type: "health", ok: true, data: response });
  } catch (error) {
    output.appendLine(`Health check failed: ${error.message || error}`);
    webview.postMessage({ type: "health", ok: false, text: "Backend not reachable. Start the FastAPI server first." });
  }
}

function getHtml(webview, extensionUri) {
  const nonce = String(Date.now());
  return `<!DOCTYPE html>
  <html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'nonce-${nonce}';" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>klogn</title>
    <style>
      :root {
        --bg: #0d1117;
        --panel: #111827;
        --surface: #182235;
        --surface2: #202d45;
        --border: #253149;
        --text: #e5eef9;
        --muted: #93a4be;
        --accent: #5dd6c0;
        --user: #244f7a;
        --assistant: #16223a;
      }
      body { margin: 0; font-family: Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif; color: var(--text); background: var(--bg); }
      .shell { display: grid; grid-template-columns: 320px 1fr; height: 100vh; }
      .sidebar { padding: 18px; background: linear-gradient(180deg, #0f172a 0%, #0d1117 100%); border-right: 1px solid var(--border); overflow: auto; }
      .main { display: flex; flex-direction: column; min-width: 0; }
      .hero { padding: 20px 24px; border-bottom: 1px solid var(--border); background: rgba(17,24,39,0.72); backdrop-filter: blur(12px); }
      .title { font-size: 20px; font-weight: 700; margin-bottom: 6px; }
      .meta { color: var(--muted); font-size: 12px; display: flex; gap: 12px; flex-wrap: wrap; }
      .card { background: var(--panel); border: 1px solid var(--border); border-radius: 16px; padding: 14px; margin-bottom: 14px; }
      .card h3 { margin: 0 0 12px; font-size: 12px; color: var(--muted); letter-spacing: 0.08em; text-transform: uppercase; }
      label { display: block; color: var(--muted); font-size: 12px; margin: 12px 0 6px; }
      input, textarea {
        width: 100%; box-sizing: border-box; border-radius: 14px; border: 1px solid var(--border);
        background: var(--surface); color: var(--text); padding: 12px 14px; outline: none;
      }
      textarea { min-height: 120px; resize: vertical; }
      .actions { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 12px; }
      button {
        border: 0; border-radius: 999px; padding: 11px 14px; cursor: pointer; color: #07111b;
        background: var(--accent); font-weight: 700;
      }
      button.secondary { background: var(--surface2); color: var(--text); border: 1px solid var(--border); }
      .chat { flex: 1; overflow: auto; padding: 18px 24px 24px; background: radial-gradient(circle at top, rgba(93,214,192,.06), transparent 30%), var(--bg); }
      .bubble { max-width: 840px; margin: 0 0 14px; padding: 14px 16px; border-radius: 18px; border: 1px solid var(--border); white-space: pre-wrap; line-height: 1.55; }
      .bubble .role { font-size: 11px; color: var(--muted); margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.08em; }
      .bubble.user { margin-left: auto; background: var(--user); }
      .bubble.assistant { background: var(--assistant); }
      .bubble.system { background: var(--surface); }
      .bubble.streaming::after { content: "▍"; animation: pulse 1s steps(1) infinite; margin-left: 2px; }
      @keyframes pulse { 50% { opacity: 0; } }
      .statusline { color: var(--muted); font-size: 12px; min-height: 18px; }
      .chips { display: flex; gap: 8px; flex-wrap: wrap; }
      .chip { padding: 8px 10px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface); color: var(--text); cursor: pointer; }
    </style>
  </head>
  <body>
    <div class="shell">
      <aside class="sidebar">
        <div class="card">
          <h3>Backend</h3>
          <label for="apiBaseUrl">Local FastAPI endpoint</label>
          <input id="apiBaseUrl" value="${getApiBaseUrl()}" />
          <div class="actions">
            <button id="refresh" class="secondary">Check backend</button>
            <button id="openDash" class="secondary">Open dashboard</button>
          </div>
          <div class="statusline" id="health">Checking backend...</div>
        </div>
        <div class="card">
          <h3>Workspace</h3>
          <label for="repoId">Repo ID</label>
          <input id="repoId" value="${getDefaultRepoId(vscode.workspace.workspaceFolders?.[0])}" />
          <label for="repoUrl">GitHub URL</label>
          <input id="repoUrl" placeholder="https://github.com/owner/repo" />
          <div class="actions">
            <button id="ingestWorkspace" class="secondary">Ingest workspace</button>
            <button id="ingestRepo">Clone & ingest</button>
          </div>
        </div>
        <div class="card">
          <h3>Quick actions</h3>
          <div class="chips">
            <button class="chip" data-prefill="Explain this repository architecture and major modules.">Summarize</button>
            <button class="chip" data-prefill="Trace the authentication flow and cite the relevant files.">Trace auth</button>
            <button class="chip" data-prefill="Find bugs, risky code paths, and missing error handling.">Debug</button>
            <button class="chip" data-prefill="Review this code for correctness and maintainability.">Review</button>
          </div>
        </div>
      </aside>
      <main class="main">
        <div class="hero">
          <div class="title">klogn</div>
          <div class="meta">
            <span id="status">Ready.</span>
            <span id="metrics">Local, private, streaming answers.</span>
          </div>
        </div>
        <div class="chat" id="chat">
          <div class="bubble assistant"><div class="role">klogn</div>Ask about your repository, or use the sidebar to ingest a workspace or GitHub repo.</div>
        </div>
        <div class="hero">
          <label for="question">Ask a question</label>
          <textarea id="question" placeholder="What does this repo do? Where is FastAPI initialized?"></textarea>
          <div class="actions">
            <button id="ask">Ask</button>
          </div>
        </div>
      </main>
    </div>
    <script nonce="${nonce}">
      const vscode = acquireVsCodeApi();
      const chat = document.getElementById('chat');
      const question = document.getElementById('question');
      const health = document.getElementById('health');
      const status = document.getElementById('status');
      const metrics = document.getElementById('metrics');
      const apiBaseUrl = document.getElementById('apiBaseUrl');
      const repoId = document.getElementById('repoId');
      const repoUrl = document.getElementById('repoUrl');
      let activeBubble = null;

      const makeBubble = (role, text, streaming = false) => {
        const el = document.createElement('div');
        el.className = `bubble ${role}` + (streaming ? ' streaming' : '');
        el.innerHTML = `<div class="role">${role === 'user' ? 'You' : role === 'system' ? 'System' : 'klogn'}</div>`;
        const body = document.createElement('div');
        body.textContent = text || '';
        el.appendChild(body);
        chat.appendChild(el);
        chat.scrollTop = chat.scrollHeight;
        return { el, body };
      };

      const appendToken = (token) => {
        if (!activeBubble) {
          activeBubble = makeBubble('assistant', '', true);
        }
        if (activeBubble.body.textContent === 'Thinking...') {
          activeBubble.body.textContent = '';
        }
        activeBubble.body.textContent += token;
        chat.scrollTop = chat.scrollHeight;
      };

      document.getElementById('ask').addEventListener('click', () => {
        const text = question.value.trim();
        if (!text) return;
        makeBubble('user', text);
        activeBubble = makeBubble('assistant', 'Thinking...', true);
        vscode.postMessage({ type: 'ask', question: text, apiBaseUrl: apiBaseUrl.value.trim() });
      });
      document.getElementById('ingestWorkspace').addEventListener('click', () => {
        vscode.postMessage({ type: 'ingestWorkspace', apiBaseUrl: apiBaseUrl.value.trim() });
      });
      document.getElementById('ingestRepo').addEventListener('click', () => {
        vscode.postMessage({ type: 'ingestGithubRepo', repoUrl: repoUrl.value.trim(), repoId: repoId.value.trim() });
      });
      document.getElementById('refresh').addEventListener('click', () => {
        vscode.postMessage({ type: 'checkHealth', apiBaseUrl: apiBaseUrl.value.trim() });
      });
      document.getElementById('openDash').addEventListener('click', () => {
        vscode.postMessage({ type: 'openDashboard', apiBaseUrl: apiBaseUrl.value.trim() });
      });
      document.querySelectorAll('.chip').forEach((chip) => {
        chip.addEventListener('click', () => { question.value = chip.dataset.prefill; question.focus(); });
      });

      window.addEventListener('message', (event) => {
        const message = event.data;
        if (message.type === 'health') {
          health.textContent = message.ok ? 'Backend ready.' : message.text;
          status.textContent = message.ok ? 'Ready.' : message.text;
        }
        if (message.type === 'status') {
          status.textContent = message.text;
          if (activeBubble) activeBubble.body.textContent = message.text;
        }
        if (message.type === 'error') {
          status.textContent = message.text;
          if (activeBubble) activeBubble.body.textContent = message.text;
        }
        if (message.type === 'streamMeta') {
          const data = message.data || {};
          metrics.textContent = `Retrieval ${data.metrics?.retrieval_ms ?? 0} ms | ${data.metrics?.chunks_used ?? 0} chunks`;
        }
        if (message.type === 'streamToken') {
          appendToken(message.text || '');
        }
        if (message.type === 'streamDone') {
          const data = message.data || {};
          if (activeBubble) {
            activeBubble.el.classList.remove('streaming');
            activeBubble.body.textContent = data.answer || activeBubble.body.textContent;
          }
          metrics.textContent = `Total ${data.metrics?.total_ms ?? 0} ms | Generation ${data.metrics?.generation_ms ?? 0} ms`;
          status.textContent = 'Ready.';
          activeBubble = null;
        }
        if (message.type === 'prefillQuestion') {
          question.value = message.question;
          question.focus();
        }
        if (message.type === 'ingestComplete') {
          health.textContent = `Indexed ${message.data.files_indexed} files in ${message.data.repo_id}.`;
          status.textContent = 'Indexing complete.';
        }
      });
    </script>
  </body>
  </html>`;
}

function getApiBaseUrl() {
  return vscode.workspace.getConfiguration("localCodebaseAssistant").get("apiBaseUrl", "http://127.0.0.1:8000");
}

function getDefaultRepoId(folder) {
  const configured = vscode.workspace.getConfiguration("localCodebaseAssistant").get("defaultRepoId", "workspace");
  return folder ? configured || folder.name : configured;
}

async function ingestRepository(apiBaseUrl, payload) {
  return postJson(`${apiBaseUrl}/ingest`, payload);
}

async function getJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`GET ${url} failed: ${response.status}`);
  }
  return response.json();
}

async function postJson(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await safeText(response);
    throw new Error(`POST ${url} failed: ${response.status} ${detail}`);
  }
  return response.json();
}

async function safeText(response) {
  try {
    return await response.text();
  } catch {
    return "";
  }
}

function deactivate() {}

module.exports = { activate, deactivate };
