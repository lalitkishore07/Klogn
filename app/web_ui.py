from __future__ import annotations

import html
import json
from textwrap import dedent


def get_repo_hub_html(app_name: str = "klogn") -> str:
    template = dedent(
        """
        <!DOCTYPE html>
        <html lang="en">
          <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <meta name="theme-color" content="#0B1020" />
            <title>__APP_NAME__ Repo Hub</title>
            <link rel="preconnect" href="https://fonts.googleapis.com" />
            <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
            <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
            <script src="https://cdn.tailwindcss.com"></script>
            <style>
              :root { color-scheme: dark; }
              body {
                margin: 0;
                font-family: Inter, system-ui, sans-serif;
                color: #e5eef9;
                background: linear-gradient(135deg, #0B1020 0%, #111827 100%);
                min-height: 100vh;
                overflow-x: hidden;
              }
              body::before {
                content: "";
                position: fixed;
                inset: 0;
                pointer-events: none;
                background-image:
                  linear-gradient(rgba(255,255,255,0.02) 1px, transparent 1px),
                  linear-gradient(90deg, rgba(255,255,255,0.02) 1px, transparent 1px);
                background-size: 58px 58px;
                opacity: 0.42;
              }
              .glass {
                background: rgba(15, 23, 42, 0.55);
                border: 1px solid rgba(255,255,255,0.10);
                backdrop-filter: blur(22px);
                box-shadow: 0 24px 80px rgba(0,0,0,0.42);
              }
              ::-webkit-scrollbar { width: 10px; height: 10px; }
              ::-webkit-scrollbar-thumb {
                background: linear-gradient(180deg, rgba(34,211,238,0.75), rgba(167,139,250,0.65));
                border-radius: 999px;
                border: 2px solid rgba(15, 23, 42, 0.5);
              }
              ::-webkit-scrollbar-track { background: rgba(15,23,42,0.55); }
            </style>
          </head>
          <body>
            <div id="root"></div>
            <script type="module">
              import React, { useCallback, useEffect, useMemo, useState } from "https://esm.sh/react@18.3.1";
              import ReactDOM from "https://esm.sh/react-dom@18.3.1/client";
              import htm from "https://esm.sh/htm@3.1.1";
              import { Github, FolderGit2, LayoutDashboard, Activity, Sparkles, Code2, ChevronRight, LoaderCircle, Bot, ArrowLeft, TerminalSquare } from "https://esm.sh/lucide-react@0.454.0?deps=react@18.3.1";

              const html = htm.bind(React.createElement);
              const apiBase = window.location.origin;
              const AGENTS = [
                { id: "retrieval", label: "Retrieval Agent", tone: "cyan", note: "Finds the most relevant code chunks." },
                { id: "explanation", label: "Explanation Agent", tone: "violet", note: "Explains architecture and flow." },
                { id: "debug", label: "Debug Agent", tone: "blue", note: "Highlights bugs and edge cases." },
                { id: "review", label: "Review Agent", tone: "slate", note: "Checks quality and code health." }
              ];

              function toneClasses(tone) {
                const map = {
                  cyan: "border-cyan-400/25 bg-cyan-400/10 text-cyan-100",
                  violet: "border-violet-400/25 bg-violet-400/10 text-violet-100",
                  blue: "border-blue-400/25 bg-blue-400/10 text-blue-100",
                  slate: "border-white/10 bg-white/5 text-slate-100"
                };
                return map[tone] || map.slate;
              }

              function Badge({ children, tone = "slate" }) {
                return html`<span className=${"inline-flex items-center gap-2 rounded-full border px-3 py-1 text-[11px] font-medium tracking-wide " + toneClasses(tone)}>${children}</span>`;
              }

              function App() {
                const [repoPath, setRepoPath] = useState("");
                const [repoId, setRepoId] = useState("assistant");
                const [gitUrl, setGitUrl] = useState("");
                const [status, setStatus] = useState({ backend: "Checking backend...", agent: "Idle", eval: "0 runs" });
                const [workspaceStats, setWorkspaceStats] = useState({ files: "—", chunks: "—" });
                const [activeAgent, setActiveAgent] = useState("Explanation Agent");
                const [agentId, setAgentId] = useState("explanation");
                const [busy, setBusy] = useState(false);
                const [log, setLog] = useState([
                  "Ready to clone a GitHub repo, index a workspace, or run an agent."
                ]);

                const pushLog = useCallback((entry) => {
                  setLog((prev) => [entry, ...prev].slice(0, 8));
                }, []);

                const loadHealth = useCallback(async () => {
                  try {
                    const response = await fetch(`${apiBase}/health`);
                    const data = await response.json();
                    const metrics = data.metrics || {};
                    setStatus({
                      backend: "Backend healthy",
                      agent: `Requests: ${metrics.requests ?? 0}`,
                      eval: `Eval runs: ${metrics.evaluation?.count ?? 0}`
                    });
                  } catch {
                    setStatus({
                      backend: "Backend offline",
                      agent: "Start FastAPI",
                      eval: "Evaluation offline"
                    });
                  }
                }, []);

                useEffect(() => {
                  loadHealth();
                }, [loadHealth]);

                const ingest = useCallback(async (fromGitHub) => {
                  const source = fromGitHub ? gitUrl.trim() : repoPath.trim();
                  if (!source) {
                    pushLog(fromGitHub ? "Paste a GitHub URL first." : "Pick a workspace folder first.");
                    return;
                  }
                  setBusy(true);
                  pushLog(fromGitHub ? `Cloning ${source}...` : `Indexing ${source}...`);
                  try {
                    const response = await fetch(`${apiBase}/ingest`, {
                      method: "POST",
                      headers: { "Content-Type": "application/json" },
                      body: JSON.stringify({
                        repo_path: source,
                        repo_id: repoId || "assistant",
                        clone: Boolean(fromGitHub)
                      })
                    });
                    const data = await response.json();
                    setWorkspaceStats({ files: data.files_indexed ?? "—", chunks: data.chunks_indexed ?? "—" });
                    if (fromGitHub) setRepoPath(source);
                    pushLog(`Indexed ${data.files_indexed ?? 0} files into ${data.chunks_indexed ?? 0} chunks.`);
                    setStatus((prev) => ({ ...prev, backend: fromGitHub ? "GitHub repo indexed" : "Workspace indexed" }));
                  } catch (error) {
                    pushLog(`Ingest failed: ${error.message || error}`);
                  } finally {
                    setBusy(false);
                    loadHealth();
                  }
                }, [gitUrl, loadHealth, pushLog, repoId, repoPath]);

                const runAgent = useCallback(async (id) => {
                  const agent = AGENTS.find((item) => item.id === id) || AGENTS[1];
                  setAgentId(agent.id);
                  setActiveAgent(agent.label);
                  setStatus((prev) => ({ ...prev, backend: `${agent.label} is running` }));
                  setBusy(true);
                  pushLog(`${agent.label} is in action now.`);
                  try {
                    const response = await fetch(`${apiBase}/agents/run`, {
                      method: "POST",
                      headers: { "Content-Type": "application/json" },
                      body: JSON.stringify({
                        agent: agent.id,
                        question: "Explain the repository architecture, important files, and risky paths.",
                        repo_id: repoId || "assistant"
                      })
                    });
                    const data = await response.json();
                    pushLog(`${agent.label} finished: ${String(data.output || "").slice(0, 120)}`);
                    setStatus((prev) => ({ ...prev, backend: `${agent.label} complete` }));
                  } catch (error) {
                    pushLog(`Agent failed: ${error.message || error}`);
                    setStatus((prev) => ({ ...prev, backend: "Agent failed" }));
                  } finally {
                    setBusy(false);
                    loadHealth();
                  }
                }, [loadHealth, pushLog, repoId]);

                return html`
                  <div className="min-h-screen px-4 py-4 sm:px-6 lg:px-8">
                    <div className="mx-auto flex min-h-[calc(100vh-2rem)] max-w-[1600px] flex-col gap-4">
                      <div className="glass rounded-[28px] px-5 py-4">
                        <div className="flex flex-wrap items-center justify-between gap-3">
                          <div>
                            <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.3em] text-slate-400">
                              <span className="inline-flex h-2 w-2 rounded-full bg-cyan-300 shadow-[0_0_18px_rgba(34,211,238,0.55)]"></span>
                              Repo workspace
                            </div>
                            <div className="mt-2 text-2xl font-extrabold tracking-tight text-slate-50">__APP_NAME__ GitHub ingest hub</div>
                          </div>
                          <div className="flex flex-wrap items-center gap-2">
                            <a href="/ui" className="inline-flex items-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-slate-100 transition hover:bg-white/10">
                              <${ArrowLeft} className="h-4 w-4" /> Chat
                            </a>
                            <a href="/evaluation/dashboard" className="inline-flex items-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm text-slate-100 transition hover:bg-white/10">
                              <${LayoutDashboard} className="h-4 w-4 text-sky-300" /> Evaluation
                            </a>
                          </div>
                        </div>
                      </div>

                      <div className="grid flex-1 min-h-0 gap-4 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)]">
                        <section className="glass min-h-0 rounded-[30px] p-5 shadow-glass">
                          <div className="mb-4 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.28em] text-slate-400">
                            <${Github} className="h-4 w-4 text-violet-300" />
                            GitHub repo posting
                          </div>
                          <div className="grid gap-4 md:grid-cols-2">
                            <div className="rounded-[24px] border border-white/10 bg-white/5 p-4">
                              <label className="mb-2 block text-[11px] uppercase tracking-[0.26em] text-slate-400">GitHub URL</label>
                              <input
                                value=${gitUrl}
                                onInput=${(event) => setGitUrl(event.target.value)}
                                className="w-full rounded-2xl border border-white/10 bg-slate-950/50 px-4 py-3 text-sm text-slate-100 outline-none transition placeholder:text-slate-500 focus:border-violet-400/50 focus:ring-2 focus:ring-violet-400/10"
                                placeholder="https://github.com/owner/repo"
                              />
                              <button
                                onClick=${() => ingest(true)}
                                disabled=${busy}
                                className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-2xl border border-violet-400/30 bg-violet-400/15 px-4 py-3 text-sm font-semibold text-violet-50 transition hover:bg-violet-400/20 disabled:opacity-60"
                              >
                                <${Github} className="h-4 w-4" /> Clone and ingest
                              </button>
                            </div>
                            <div className="rounded-[24px] border border-white/10 bg-white/5 p-4">
                              <label className="mb-2 block text-[11px] uppercase tracking-[0.26em] text-slate-400">Workspace path</label>
                              <input
                                value=${repoPath}
                                onInput=${(event) => setRepoPath(event.target.value)}
                                className="w-full rounded-2xl border border-white/10 bg-slate-950/50 px-4 py-3 text-sm text-slate-100 outline-none transition placeholder:text-slate-500 focus:border-cyan-400/50 focus:ring-2 focus:ring-cyan-400/10"
                                placeholder="D:/AI/CodeBaseAssistant"
                              />
                              <button
                                onClick=${() => ingest(false)}
                                disabled=${busy}
                                className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-2xl border border-cyan-400/30 bg-cyan-400/15 px-4 py-3 text-sm font-semibold text-cyan-50 transition hover:bg-cyan-400/20 disabled:opacity-60"
                              >
                                <${FolderGit2} className="h-4 w-4" /> Ingest workspace
                              </button>
                            </div>
                            <div className="rounded-[24px] border border-white/10 bg-white/5 p-4">
                              <label className="mb-2 block text-[11px] uppercase tracking-[0.26em] text-slate-400">Repo ID</label>
                              <input
                                value=${repoId}
                                onInput=${(event) => setRepoId(event.target.value)}
                                className="w-full rounded-2xl border border-white/10 bg-slate-950/50 px-4 py-3 text-sm text-slate-100 outline-none transition placeholder:text-slate-500 focus:border-blue-400/50 focus:ring-2 focus:ring-blue-400/10"
                                placeholder="assistant"
                              />
                              <button
                                onClick=${loadHealth}
                                className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm font-medium text-slate-100 transition hover:bg-white/10"
                              >
                                <${Activity} className="h-4 w-4 text-emerald-300" /> Refresh backend status
                              </button>
                            </div>
                            <div className="rounded-[24px] border border-white/10 bg-slate-950/45 p-4">
                              <div className="mb-2 text-[11px] uppercase tracking-[0.26em] text-slate-400">Recent activity</div>
                              <div className="space-y-2 text-sm text-slate-300">
                                ${log.map((item) => html`<div className="rounded-2xl border border-white/8 bg-white/5 px-3 py-2">${item}</div>`)}
                              </div>
                            </div>
                          </div>
                        </section>

                        <aside className="glass min-h-0 rounded-[30px] p-5 shadow-glass">
                          <div className="mb-4 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.28em] text-slate-400">
                            <${Code2} className="h-4 w-4 text-cyan-300" />
                            Agent in action
                          </div>
                          <div className="mb-4 rounded-[24px] border border-cyan-400/20 bg-cyan-400/10 p-4">
                            <div className="flex items-center justify-between gap-2">
                              <div>
                                <div className="text-[11px] uppercase tracking-[0.26em] text-slate-400">Current agent</div>
                                <div className="mt-2 text-2xl font-extrabold text-slate-50">${activeAgent}</div>
                              </div>
                              <span className="inline-flex items-center gap-2 rounded-full border border-emerald-400/30 bg-emerald-400/10 px-3 py-1 text-[11px] font-semibold text-emerald-200">
                                <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_18px_rgba(52,211,153,0.55)]"></span>
                                ${busy ? "Working" : "Ready"}
                              </span>
                            </div>
                            <div className="mt-3 text-sm text-slate-300">The selected agent is the one we will route into the backend workflow when you press run.</div>
                          </div>
                          <div className="grid grid-cols-2 gap-2">
                            ${AGENTS.map((agent) => html`
                              <button
                                key=${agent.id}
                                onClick=${() => { setAgentId(agent.id); setActiveAgent(agent.label); }}
                                className=${`rounded-2xl border px-3 py-3 text-left text-sm font-semibold transition ${agentId === agent.id ? "border-cyan-400/40 bg-cyan-400/15 text-cyan-50" : "border-white/10 bg-white/5 text-slate-200 hover:border-white/20 hover:bg-white/8"}`}
                              >
                                <div>${agent.label}</div>
                                <div className="mt-1 text-[10px] font-medium uppercase tracking-[0.24em] text-slate-400">${agent.note}</div>
                              </button>
                            `)}
                          </div>
                          <button
                            onClick=${() => runAgent(agentId)}
                            disabled=${busy}
                            className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-2xl border border-cyan-400/30 bg-gradient-to-br from-cyan-400/18 to-violet-400/18 px-4 py-3 text-sm font-semibold text-cyan-50 transition hover:from-cyan-400/24 hover:to-violet-400/24 disabled:opacity-60"
                          >
                            <${ChevronRight} className="h-4 w-4" /> Run active agent
                          </button>

                          <div className="mt-4 grid gap-3">
                            <div className="rounded-[24px] border border-white/10 bg-white/5 p-4">
                              <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.26em] text-slate-400">
                                <${Sparkles} className="h-4 w-4 text-violet-300" /> Live stats
                              </div>
                              <div className="space-y-2 text-sm text-slate-300">
                                <div className="flex items-center justify-between"><span>Backend</span><span className="text-slate-100">${status.backend}</span></div>
                                <div className="flex items-center justify-between"><span>Agent</span><span className="text-slate-100">${status.agent}</span></div>
                                <div className="flex items-center justify-between"><span>Evaluation</span><span className="text-slate-100">${status.eval}</span></div>
                              </div>
                            </div>
                            <div className="rounded-[24px] border border-white/10 bg-slate-950/45 p-4">
                              <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.26em] text-slate-400">
                                <${TerminalSquare} className="h-4 w-4 text-violet-300" /> Indexed output
                              </div>
                              <div className="space-y-2 text-sm text-slate-300">
                                <div className="flex items-center justify-between"><span>Files</span><span className="text-slate-100">${workspaceStats.files}</span></div>
                                <div className="flex items-center justify-between"><span>Chunks</span><span className="text-slate-100">${workspaceStats.chunks}</span></div>
                              </div>
                            </div>
                          </div>
                        </aside>
                      </div>
                    </div>
                  </div>
                `;
              }

              ReactDOM.createRoot(document.getElementById("root")).render(html`<${App} />`);
            </script>
          </body>
        </html>
        """
    )
    return template.replace("__APP_NAME__", html.escape(app_name))


def get_evaluation_dashboard_html(summary: dict | None = None, app_name: str = "klogn") -> str:
    template = dedent(
        """
        <!DOCTYPE html>
        <html lang="en">
          <head>
            <meta charset="UTF-8" />
            <meta name="viewport" content="width=device-width, initial-scale=1.0" />
            <meta name="theme-color" content="#0B1020" />
            <title>__APP_NAME__ Evaluation Dashboard</title>
            <link rel="preconnect" href="https://fonts.googleapis.com" />
            <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
            <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
            <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.4/dist/chart.umd.min.js"></script>
            <script src="https://cdn.tailwindcss.com"></script>
            <style>
              :root { color-scheme: dark; }
              body {
                margin: 0;
                font-family: Inter, system-ui, sans-serif;
                color: #e5eef9;
                background: linear-gradient(135deg, #0B1020 0%, #111827 100%);
                min-height: 100vh;
                overflow-x: hidden;
              }
              body::before {
                content: "";
                position: fixed;
                inset: 0;
                pointer-events: none;
                background-image:
                  linear-gradient(rgba(255,255,255,0.02) 1px, transparent 1px),
                  linear-gradient(90deg, rgba(255,255,255,0.02) 1px, transparent 1px);
                background-size: 58px 58px;
                opacity: 0.42;
              }
              .glass {
                background: rgba(15, 23, 42, 0.52);
                border: 1px solid rgba(255,255,255,0.10);
                backdrop-filter: blur(20px);
                box-shadow: 0 24px 80px rgba(0,0,0,0.4);
              }
              canvas { width: 100% !important; height: 300px !important; }
              ::-webkit-scrollbar { width: 10px; height: 10px; }
              ::-webkit-scrollbar-thumb {
                background: linear-gradient(180deg, rgba(34,211,238,0.75), rgba(167,139,250,0.65));
                border-radius: 999px;
                border: 2px solid rgba(15, 23, 42, 0.5);
              }
              ::-webkit-scrollbar-track { background: rgba(15,23,42,0.55); }
            </style>
          </head>
          <body>
            <div id="root"></div>
            <script>
              window.__DASHBOARD__ = __SUMMARY__;
            </script>
            <script type="module">
              import React, { useEffect, useMemo, useState } from "https://esm.sh/react@18.3.1";
              import ReactDOM from "https://esm.sh/react-dom@18.3.1/client";
              import htm from "https://esm.sh/htm@3.1.1";
              import { Activity, Gauge, LayoutDashboard, ShieldAlert, TimerReset, FileCode2, ArrowLeft, Sparkles } from "https://esm.sh/lucide-react@0.454.0?deps=react@18.3.1";

              const html = htm.bind(React.createElement);
              const apiBase = window.location.origin;

              function Stat({ icon: Icon, label, value, tone = "cyan" }) {
                const tones = {
                  cyan: "text-cyan-300",
                  violet: "text-violet-300",
                  blue: "text-blue-300",
                  amber: "text-amber-300",
                };
                return html`
                  <div className="glass rounded-[24px] p-4">
                    <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.26em] text-slate-400">
                      <${Icon} className=${`h-4 w-4 ${tones[tone] || tones.cyan}`} /> ${label}
                    </div>
                    <div className="text-3xl font-extrabold text-slate-50">${value}</div>
                  </div>
                `;
              }

              function App() {
                const [summary, setSummary] = useState(window.__DASHBOARD__ || {});
                const metrics = summary.metrics || {};
                const recent = summary.recent || [];
                const labels = summary.labels || {};

                useEffect(() => {
                  const load = async () => {
                    try {
                      const evalRes = await fetch(`${apiBase}/evaluation/summary`).then((r) => r.json());
                      setSummary(evalRes || {});
                    } catch {
                      // keep initial payload
                    }
                  };
                  load();
                }, []);

                useEffect(() => {
                  const makeCharts = () => {
                    const latencyCtx = document.getElementById("latencyChart")?.getContext("2d");
                    const qualityCtx = document.getElementById("qualityChart")?.getContext("2d");
                    const labelCtx = document.getElementById("labelChart")?.getContext("2d");
                    const latencyData = recent.slice(-8).map((item) => item.metrics?.total_ms || 0);
                    const retrievalData = recent.slice(-8).map((item) => item.metrics?.retrieval_ms || 0);
                    const generationData = recent.slice(-8).map((item) => item.metrics?.generation_ms || 0);
                    if (window.__latencyChart) window.__latencyChart.destroy();
                    if (window.__qualityChart) window.__qualityChart.destroy();
                    if (window.__labelChart) window.__labelChart.destroy();
                    if (latencyCtx) {
                      window.__latencyChart = new Chart(latencyCtx, {
                        type: "line",
                        data: {
                          labels: latencyData.map((_, i) => `Run ${i + 1}`),
                          datasets: [
                            { label: "Total ms", data: latencyData, borderColor: "#22d3ee", tension: 0.35, fill: false },
                            { label: "Retrieval ms", data: retrievalData, borderColor: "#a78bfa", tension: 0.35, fill: false },
                            { label: "Generation ms", data: generationData, borderColor: "#60a5fa", tension: 0.35, fill: false }
                          ]
                        },
                        options: {
                          responsive: true,
                          maintainAspectRatio: false,
                          plugins: { legend: { labels: { color: "#cbd5e1" } } },
                          scales: {
                            x: { ticks: { color: "#94a3b8" }, grid: { color: "rgba(148,163,184,0.12)" } },
                            y: { ticks: { color: "#94a3b8" }, grid: { color: "rgba(148,163,184,0.12)" } }
                          }
                        }
                      });
                    }
                    if (qualityCtx) {
                      window.__qualityChart = new Chart(qualityCtx, {
                        type: "doughnut",
                        data: {
                          labels: ["Evaluation runs", "Remainder"],
                          datasets: [{
                            data: [summary.count || 0, Math.max(1, 100 - (summary.count || 0))],
                            backgroundColor: ["#22d3ee", "rgba(148,163,184,0.2)"],
                            borderWidth: 0
                          }]
                        },
                        options: {
                          cutout: "70%",
                          plugins: { legend: { labels: { color: "#cbd5e1" } } }
                        }
                      });
                    }
                    if (labelCtx) {
                      const labelEntries = Object.entries(labels);
                      window.__labelChart = new Chart(labelCtx, {
                        type: "bar",
                        data: {
                          labels: labelEntries.map(([label]) => label),
                          datasets: [{
                            label: "Runs",
                            data: labelEntries.map(([, value]) => value),
                            backgroundColor: ["#22d3ee", "#60a5fa", "#a78bfa", "#34d399", "#f59e0b"]
                          }]
                        },
                        options: {
                          plugins: { legend: { display: false } },
                          scales: {
                            x: { ticks: { color: "#94a3b8" }, grid: { color: "rgba(148,163,184,0.10)" } },
                            y: { ticks: { color: "#94a3b8" }, grid: { color: "rgba(148,163,184,0.10)" } }
                          }
                        }
                      });
                    }
                  };
                  makeCharts();
                }, [summary, recent, labels]);

                return html`
                  <div className="mx-auto max-w-[1600px] px-4 py-5 sm:px-6 lg:px-8">
                    <div className="glass mb-5 rounded-[30px] p-5">
                      <div className="flex flex-wrap items-center justify-between gap-4">
                        <div>
                          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.3em] text-slate-400">
                            <${LayoutDashboard} className="h-4 w-4 text-cyan-300" /> Evaluation dashboard
                          </div>
                          <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-slate-50">klogn quality, latency, and retrieval analytics</h1>
                          <p className="mt-2 max-w-3xl text-sm text-slate-400">Track how the assistant behaves over time, how quickly it responds, and how much context it uses for grounded answers.</p>
                        </div>
                        <a href="/ui" className="inline-flex items-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-4 py-3 text-sm font-medium text-slate-100 transition hover:bg-white/8">
                          <${ArrowLeft} className="h-4 w-4" /> Back to chat
                        </a>
                      </div>
                    </div>

                    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
                      <${Stat} icon=${Activity} label="Evaluation runs" value=${summary.count || 0} tone="cyan" />
                      <${Stat} icon=${TimerReset} label="Avg total ms" value=${metrics.avg_total_ms || 0} tone="blue" />
                      <${Stat} icon=${Gauge} label="Avg retrieval ms" value=${metrics.avg_retrieval_ms || 0} tone="violet" />
                      <${Stat} icon=${ShieldAlert} label="Avg hallucination" value=${metrics.avg_hallucination_score || 0} tone="amber" />
                    </div>

                    <div className="mt-4 grid gap-4 xl:grid-cols-2">
                      <div className="glass rounded-[28px] p-5">
                        <div className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-[0.25em] text-slate-400">
                          <${TimerReset} className="h-4 w-4 text-cyan-300" /> Latency trends
                        </div>
                        <canvas id="latencyChart"></canvas>
                      </div>
                      <div className="glass rounded-[28px] p-5">
                        <div className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-[0.25em] text-slate-400">
                          <${Sparkles} className="h-4 w-4 text-violet-300" /> Evaluation coverage
                        </div>
                        <canvas id="qualityChart"></canvas>
                      </div>
                    </div>

                    <div className="mt-4 grid gap-4 xl:grid-cols-2">
                      <div className="glass rounded-[28px] p-5">
                        <div className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-[0.25em] text-slate-400">
                          <${FileCode2} className="h-4 w-4 text-blue-300" /> Labels
                        </div>
                        <canvas id="labelChart"></canvas>
                      </div>
                      <div className="glass rounded-[28px] p-5">
                        <div className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-[0.25em] text-slate-400">
                          <${Activity} className="h-4 w-4 text-emerald-300" /> Recent runs
                        </div>
                        <div className="overflow-hidden rounded-2xl border border-white/10">
                          <table className="min-w-full text-left text-sm">
                            <thead className="bg-white/5 text-slate-400">
                              <tr>
                                <th className="px-4 py-3 font-medium">Repo</th>
                                <th className="px-4 py-3 font-medium">Question</th>
                                <th className="px-4 py-3 font-medium">Latency</th>
                                <th className="px-4 py-3 font-medium">Hallucination</th>
                              </tr>
                            </thead>
                            <tbody>
                              ${recent.slice(-10).reverse().map((item) => html`
                                <tr className="border-t border-white/10">
                                  <td className="px-4 py-3 text-slate-200">${item.repo_id}</td>
                                  <td className="px-4 py-3 text-slate-300">${(item.question || "").slice(0, 120)}</td>
                                  <td className="px-4 py-3 text-slate-300">${item.metrics?.total_ms || 0} ms</td>
                                  <td className="px-4 py-3 text-slate-300">${item.hallucination_score || 0}</td>
                                </tr>
                              `)}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    </div>
                  </div>
                `;
              }

              ReactDOM.createRoot(document.getElementById("root")).render(html`<${App} />`);
            </script>
          </body>
        </html>
        """
    )
    return template.replace("__APP_NAME__", html.escape(app_name)).replace("__SUMMARY__", json.dumps(summary or {}, ensure_ascii=False).replace("<", "\\u003c"))
