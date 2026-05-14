import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { TopBar } from "./components/TopBar";
import { Sidebar } from "./components/Sidebar";
import { MessageList } from "./components/MessageBubble";
import { Composer } from "./components/Composer";
import { InspectorPanel } from "./components/InspectorPanel";
import {
  fetchEvaluationSummary,
  fetchHealth,
  getApiBase,
  ingestRepo,
  runAgent,
  streamAsk,
} from "./lib/api";
import { MODE_PREFIX, type AskMode, type ChatMessage, type Citation } from "./types";

const APP_NAME = import.meta.env.VITE_APP_NAME ?? "klogn";

const QUICK_PROMPTS = [
  { title: "Architecture", prompt: "Explain the architecture and main responsibilities of this repository." },
  { title: "Request flow", prompt: "Trace the API request flow from entrypoint to response." },
  { title: "Risk scan", prompt: "Find suspicious code, edge cases, and failure points worth reviewing." },
  { title: "Auth (if any)", prompt: "Explain how authentication/authorization is structured (or why it is absent)." },
];

function newId() {
  return globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export default function App() {
  const apiBase = useMemo(() => getApiBase(), []);
  const chatScrollRef = useRef<HTMLDivElement | null>(null);

  const [mode, setMode] = useState<AskMode>("Explain");
  const [repoId, setRepoId] = useState("assistant");
  const [repoPath, setRepoPath] = useState("");
  const [gitUrl, setGitUrl] = useState("");
  const [agentId, setAgentId] = useState("explanation");

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: newId(),
      role: "assistant",
      content:
        "Workspace online. Index a repository, then ask grounded questions. Citations and metrics will appear in the inspector as answers complete.",
      createdAt: Date.now(),
    },
  ]);
  const [draft, setDraft] = useState("");

  const [busy, setBusy] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [indexing, setIndexing] = useState(false);

  const [backendOnline, setBackendOnline] = useState(false);
  const [requests, setRequests] = useState(0);
  const [statusLine, setStatusLine] = useState("Connecting to backend…");

  const [workspaceStats, setWorkspaceStats] = useState<{ files: string | number; chunks: string | number; repo: string }>(
    { files: "—", chunks: "—", repo: "workspace" },
  );

  const [citations, setCitations] = useState<Citation[]>([]);
  const [lastMetrics, setLastMetrics] = useState<Record<string, string | number | undefined> | null>(null);
  const [lastModel, setLastModel] = useState<string | null>(null);
  const [agentLog, setAgentLog] = useState<string[]>([]);

  const appendMessage = useCallback((role: ChatMessage["role"], content: string, streamingFlag = false, id = newId()) => {
    const msg: ChatMessage = { id, role, content, streaming: streamingFlag, createdAt: Date.now() };
    setMessages((prev) => [...prev, msg]);
    return id;
  }, []);

  const updateMessage = useCallback((id: string, updater: (m: ChatMessage) => Partial<ChatMessage>) => {
    setMessages((prev) => prev.map((m) => (m.id === id ? { ...m, ...updater(m) } : m)));
  }, []);

  const refreshHealth = useCallback(async () => {
    try {
      const data = await fetchHealth(apiBase);
      setBackendOnline(true);
      const snap = data.metrics ?? {};
      setRequests(Number(snap.requests ?? 0));
      let evalCount = Number((snap.evaluation as { count?: number } | undefined)?.count ?? 0);
      try {
        const s = await fetchEvaluationSummary(apiBase);
        const c = Number((s as { count?: number }).count ?? 0);
        if (!Number.isNaN(c)) evalCount = c;
      } catch {
        // ignore
      }
      setStatusLine(`Healthy · eval runs ${evalCount} · avg latency ${Number(snap.avg_latency_ms ?? 0).toFixed(1)} ms`);
    } catch {
      setBackendOnline(false);
      setStatusLine("Backend unreachable · start `uvicorn app.main:app --reload`");
    }
  }, [apiBase]);

  useEffect(() => {
    void refreshHealth();
    const t = window.setInterval(() => void refreshHealth(), 12000);
    return () => window.clearInterval(t);
  }, [refreshHealth]);

  useEffect(() => {
    const el = chatScrollRef.current;
    if (!el) return;
    el.scrollTop = el.scrollHeight;
  }, [messages, streaming]);

  const modeQuestion = useCallback(
    (text: string) => {
      const prefix = MODE_PREFIX[mode] ?? "";
      return `${prefix}${text.trim()}`;
    },
    [mode],
  );

  const ask = useCallback(async () => {
    const text = draft.trim();
    if (!text || streaming) return;
    const question = modeQuestion(text);
    appendMessage("user", question, false, newId());
    const assistantId = appendMessage("assistant", "", true, newId());
    setDraft("");
    setStreaming(true);
    setBusy(true);
    setCitations([]);
    setLastMetrics(null);
    setLastModel(null);
    try {
      await streamAsk(apiBase, repoId || "assistant", question, 4, {
        onMetadata: (meta) => {
          const m = meta.metrics ?? {};
          setStatusLine(`Streaming… retrieval ${Number(m.retrieval_ms ?? 0).toFixed(1)} ms`);
        },
        onToken: (tok) => {
          updateMessage(assistantId, (msg) => ({ content: msg.content + tok, streaming: true }));
        },
        onDone: (payload) => {
          updateMessage(assistantId, () => ({ content: payload.answer, streaming: false }));
          setCitations(payload.citations ?? []);
          setLastMetrics(payload.metrics ?? null);
          setLastModel(payload.model ?? null);
          const total = payload.metrics?.total_ms;
          const gen = payload.metrics?.generation_ms;
          setStatusLine(`Ready · total ${String(total ?? "—")} ms · generation ${String(gen ?? "—")} ms`);
        },
        onError: (err) => {
          updateMessage(assistantId, () => ({ content: `Stream error: ${err}`, streaming: false }));
          setStatusLine("Stream error");
        },
      });
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      updateMessage(assistantId, () => ({ content: `Ask failed: ${msg}`, streaming: false }));
      setStatusLine("Ask failed");
    } finally {
      setStreaming(false);
      setBusy(false);
      void refreshHealth();
    }
  }, [apiBase, appendMessage, draft, modeQuestion, refreshHealth, repoId, streaming, updateMessage]);

  const ingestLocal = useCallback(async () => {
    const path = repoPath.trim();
    if (!path) {
      appendMessage("system", "Add a workspace path before indexing.");
      return;
    }
    setIndexing(true);
    setBusy(true);
    appendMessage("system", `Indexing local workspace:\n${path}`);
    try {
      const data = await ingestRepo(apiBase, { repo_path: path, repo_id: repoId || "assistant", clone: false });
      setWorkspaceStats({ files: data.files_indexed, chunks: data.chunks_indexed, repo: data.repo_id });
      appendMessage("system", `Indexed ${data.files_indexed} files → ${data.chunks_indexed} chunks (repo_id=${data.repo_id}).`);
      setStatusLine("Workspace indexed");
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      appendMessage("system", `Ingest failed: ${msg}`);
    } finally {
      setIndexing(false);
      setBusy(false);
      void refreshHealth();
    }
  }, [apiBase, appendMessage, refreshHealth, repoId, repoPath]);

  const ingestGitHub = useCallback(async () => {
    const url = gitUrl.trim();
    if (!url) {
      appendMessage("system", "Paste a GitHub URL first.");
      return;
    }
    setIndexing(true);
    setBusy(true);
    appendMessage("system", `Cloning + indexing:\n${url}`);
    try {
      const data = await ingestRepo(apiBase, { repo_path: url, repo_id: repoId || undefined, clone: true });
      setWorkspaceStats({ files: data.files_indexed, chunks: data.chunks_indexed, repo: data.repo_id });
      setRepoPath(url);
      appendMessage("system", `Clone complete. Indexed ${data.files_indexed} files → ${data.chunks_indexed} chunks.`);
      setStatusLine("Repository cloned + indexed");
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      appendMessage("system", `Clone/index failed: ${msg}`);
    } finally {
      setIndexing(false);
      setBusy(false);
      void refreshHealth();
    }
  }, [apiBase, appendMessage, gitUrl, refreshHealth, repoId]);

  const handleRunAgent = useCallback(async () => {
    const question =
      draft.trim() ||
      "Explain the repository architecture, important modules, and any risky code paths you can infer from context.";
    setBusy(true);
    appendMessage("system", `Running ${agentId} agent…`);
    try {
      const data = await runAgent(apiBase, agentId, question, repoId || "assistant");
      const cites = (data.data?.citations ?? [])
        .map((c) => `- ${c.path}:${c.start_line}-${c.end_line}${c.symbol ? ` (${c.symbol})` : ""}`)
        .join("\n");
      const body = `${data.output}${cites ? `\n\nSources:\n${cites}` : ""}`;
      appendMessage("assistant", body);
      setAgentLog((prev) => [`${data.name}: ok`, ...prev].slice(0, 12));
      setStatusLine(`Agent complete · ${data.name}`);
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      appendMessage("system", `Agent failed: ${msg}`);
      setAgentLog((prev) => [`${agentId}: failed`, ...prev].slice(0, 12));
    } finally {
      setBusy(false);
      void refreshHealth();
    }
  }, [agentId, apiBase, appendMessage, draft, refreshHealth, repoId]);

  const openDashboard = useCallback(() => {
    window.open(`${apiBase}/evaluation/dashboard`, "_blank", "noopener,noreferrer");
  }, [apiBase]);

  return (
    <div className="min-h-full px-3 py-3 sm:px-4 sm:py-4">
      <div className="mx-auto flex min-h-[calc(100vh-1.5rem)] max-w-[1680px] flex-col gap-3">
        <TopBar appName={APP_NAME} backendOnline={backendOnline} statusLine={statusLine} />

        <div className="grid min-h-0 flex-1 gap-3 lg:grid-cols-[320px_minmax(0,1fr)_340px]">
          <Sidebar
            mode={mode}
            onModeChange={setMode}
            repoId={repoId}
            onRepoId={setRepoId}
            repoPath={repoPath}
            onRepoPath={setRepoPath}
            gitUrl={gitUrl}
            onGitUrl={setGitUrl}
            agentId={agentId}
            onAgentId={setAgentId}
            onIngestLocal={ingestLocal}
            onIngestGitHub={ingestGitHub}
            onRunAgent={handleRunAgent}
            onRefresh={() => void refreshHealth()}
            onOpenDashboard={openDashboard}
            busy={busy}
            indexing={indexing}
            workspaceStats={workspaceStats}
            backendOnline={backendOnline}
            requests={requests}
          />

          <section className="glass-panel flex min-h-0 flex-col rounded-[22px]">
            <div className="border-b border-white/[0.06] px-4 py-3">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="text-[10px] font-semibold uppercase tracking-[0.28em] text-slate-400">Conversation</div>
                  <div className="mt-1 text-sm font-semibold text-slate-100">Grounded coding assistant</div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-1 font-mono text-[10px] text-slate-300">
                    repo_id={repoId || "assistant"}
                  </span>
                  <AnimatePresence>
                    {streaming ? (
                      <motion.span
                        key="pulse"
                        initial={{ opacity: 0, scale: 0.9 }}
                        animate={{ opacity: 1, scale: 1 }}
                        exit={{ opacity: 0, scale: 0.9 }}
                        className="inline-flex items-center gap-2 rounded-full border border-cyan-400/25 bg-cyan-400/10 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.18em] text-cyan-100"
                      >
                        <span className="h-2 w-2 rounded-full bg-cyan-300 shadow-[0_0_16px_rgba(34,211,238,0.55)] animate-pulse" />
                        Generating
                      </motion.span>
                    ) : null}
                  </AnimatePresence>
                </div>
              </div>
            </div>

            <div ref={chatScrollRef} className="thin-scrollbar min-h-0 flex-1 overflow-y-auto px-4 py-4">
              <MessageList messages={messages} />
            </div>

            <div className="border-t border-white/[0.06] p-4">
              <Composer
                value={draft}
                onChange={setDraft}
                onSend={() => void ask()}
                disabled={!draft.trim()}
                busy={busy || streaming}
                quickPrompts={QUICK_PROMPTS}
              />
            </div>
          </section>

          <div className="hidden min-h-0 lg:block">
            <InspectorPanel
              citations={citations}
              lastMetrics={lastMetrics}
              lastModel={lastModel}
              agentLog={agentLog}
              busy={busy || streaming}
            />
          </div>
        </div>

        {/* Mobile inspector */}
        <div className="lg:hidden">
          <InspectorPanel
            citations={citations}
            lastMetrics={lastMetrics}
            lastModel={lastModel}
            agentLog={agentLog}
            busy={busy || streaming}
          />
        </div>
      </div>
    </div>
  );
}
