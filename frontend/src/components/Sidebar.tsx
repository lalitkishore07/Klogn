import {
  Activity,
  Bot,
  ChevronRight,
  Code2,
  FolderGit2,
  Github,
  LayoutDashboard,
  Loader2,
  TerminalSquare,
} from "lucide-react";
import { motion } from "framer-motion";
import { CollapsibleSection } from "./CollapsibleSection";
import { ModeSegmented } from "./ModeSegmented";
import type { AskMode } from "../types";
import { cn } from "../lib/cn";

const AGENTS = [
  { id: "retrieval", label: "Retrieval" },
  { id: "explanation", label: "Explain" },
  { id: "debug", label: "Debug" },
  { id: "review", label: "Review" },
] as const;

export interface SidebarProps {
  mode: AskMode;
  onModeChange: (m: AskMode) => void;
  repoId: string;
  onRepoId: (v: string) => void;
  repoPath: string;
  onRepoPath: (v: string) => void;
  gitUrl: string;
  onGitUrl: (v: string) => void;
  agentId: string;
  onAgentId: (id: string) => void;
  onIngestLocal: () => void;
  onIngestGitHub: () => void;
  onRunAgent: () => void;
  onRefresh: () => void;
  onOpenDashboard: () => void;
  busy: boolean;
  indexing: boolean;
  workspaceStats: { files: string | number; chunks: string | number; repo: string };
  backendOnline: boolean;
  requests: number;
}

export function Sidebar({
  mode,
  onModeChange,
  repoId,
  onRepoId,
  repoPath,
  onRepoPath,
  gitUrl,
  onGitUrl,
  agentId,
  onAgentId,
  onIngestLocal,
  onIngestGitHub,
  onRunAgent,
  onRefresh,
  onOpenDashboard,
  busy,
  indexing,
  workspaceStats,
  backendOnline,
  requests,
}: SidebarProps) {
  return (
    <aside className="glass-panel flex min-h-0 w-full flex-col rounded-[22px] lg:max-w-none">
      <div className="border-b border-white/[0.06] px-4 py-3">
        <div className="flex items-center justify-between gap-3">
          <div>
            <div className="text-[10px] font-semibold uppercase tracking-[0.28em] text-slate-400">Workspace rail</div>
            <div className="mt-1 text-sm font-semibold text-slate-100">Controls</div>
          </div>
          <div className="flex items-center gap-2">
            <span
              className={cn(
                "rounded-full border px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.18em]",
                backendOnline
                  ? "border-emerald-400/25 bg-emerald-400/10 text-emerald-100"
                  : "border-rose-400/25 bg-rose-400/10 text-rose-100",
              )}
            >
              {backendOnline ? "Online" : "Offline"}
            </span>
            <span className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-1 font-mono text-[10px] text-slate-300">
              req {requests}
            </span>
          </div>
        </div>
      </div>

      <div className="thin-scrollbar flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto p-4">
        <div className="rounded-2xl border border-white/[0.08] bg-black/20 p-3">
          <div className="mb-2 text-[10px] font-semibold uppercase tracking-[0.26em] text-slate-400">Ask mode</div>
          <ModeSegmented value={mode} onChange={onModeChange} />
        </div>

        <CollapsibleSection
          title="Workspace"
          icon={<FolderGit2 className="h-4 w-4 text-cyan-200" />}
          badge={
            <div className="flex flex-wrap gap-2">
              <span className="rounded-full border border-white/10 bg-white/[0.04] px-2 py-0.5 font-mono text-[10px] text-slate-300">
                {String(workspaceStats.repo)}
              </span>
              <span className="rounded-full border border-blue-400/20 bg-blue-400/10 px-2 py-0.5 font-mono text-[10px] text-blue-100">
                files {String(workspaceStats.files)}
              </span>
              <span className="rounded-full border border-violet-400/20 bg-violet-400/10 px-2 py-0.5 font-mono text-[10px] text-violet-100">
                chunks {String(workspaceStats.chunks)}
              </span>
            </div>
          }
        >
          {indexing ? (
            <div className="mb-3 overflow-hidden rounded-full border border-white/10 bg-black/30">
              <motion.div
                className="h-1.5 w-1/3 rounded-full bg-gradient-to-r from-cyan-400 via-blue-400 to-violet-400"
                animate={{ x: ["-120%", "320%"] }}
                transition={{ duration: 1.15, repeat: Infinity, ease: "linear" }}
              />
            </div>
          ) : null}

          <label className="mb-1.5 block text-[10px] font-semibold uppercase tracking-[0.22em] text-slate-500">Repo id</label>
          <input
            value={repoId}
            onChange={(e) => onRepoId(e.target.value)}
            className="mb-3 w-full rounded-xl border border-white/10 bg-black/30 px-3 py-2.5 text-sm text-slate-100 outline-none transition placeholder:text-slate-600 focus:border-cyan-400/40 focus:shadow-[0_0_0_3px_rgba(34,211,238,0.10)]"
            placeholder="assistant"
          />

          <label className="mb-1.5 block text-[10px] font-semibold uppercase tracking-[0.22em] text-slate-500">Local path</label>
          <input
            value={repoPath}
            onChange={(e) => onRepoPath(e.target.value)}
            className="mb-3 w-full rounded-xl border border-white/10 bg-black/30 px-3 py-2.5 font-mono text-[12px] text-slate-100 outline-none transition placeholder:text-slate-600 focus:border-violet-400/35 focus:shadow-[0_0_0_3px_rgba(167,139,250,0.10)]"
            placeholder="D:/AI/CodeBaseAssistant"
          />

          <div className="grid grid-cols-1 gap-2">
            <motion.button
              type="button"
              whileHover={{ y: -1 }}
              whileTap={{ scale: 0.99 }}
              onClick={onIngestLocal}
              disabled={busy}
              className="inline-flex items-center justify-center gap-2 rounded-2xl border border-cyan-400/30 bg-gradient-to-br from-cyan-400/14 to-blue-500/10 px-4 py-2.5 text-sm font-semibold text-cyan-50 transition hover:from-cyan-400/18 hover:to-blue-500/12 disabled:opacity-45"
            >
              {indexing ? <Loader2 className="h-4 w-4 animate-spin" /> : <FolderGit2 className="h-4 w-4" />}
              Index workspace
            </motion.button>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={onRefresh}
                className="inline-flex items-center justify-center gap-2 rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2 text-[11px] font-semibold text-slate-200 transition hover:bg-white/[0.07]"
              >
                <Activity className="h-4 w-4 text-emerald-300" />
                Refresh
              </button>
              <button
                type="button"
                onClick={onOpenDashboard}
                className="inline-flex items-center justify-center gap-2 rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-2 text-[11px] font-semibold text-slate-200 transition hover:bg-white/[0.07]"
              >
                <LayoutDashboard className="h-4 w-4 text-sky-300" />
                Metrics
              </button>
            </div>
          </div>
        </CollapsibleSection>

        <CollapsibleSection title="GitHub" icon={<Github className="h-4 w-4 text-violet-200" />} defaultOpen={false}>
          <label className="mb-1.5 block text-[10px] font-semibold uppercase tracking-[0.22em] text-slate-500">Repo URL</label>
          <input
            value={gitUrl}
            onChange={(e) => onGitUrl(e.target.value)}
            className="mb-3 w-full rounded-xl border border-white/10 bg-black/30 px-3 py-2.5 font-mono text-[12px] text-slate-100 outline-none transition placeholder:text-slate-600 focus:border-violet-400/35 focus:shadow-[0_0_0_3px_rgba(167,139,250,0.10)]"
            placeholder="https://github.com/owner/repo"
          />
          <motion.button
            type="button"
            whileHover={{ y: -1 }}
            whileTap={{ scale: 0.99 }}
            onClick={onIngestGitHub}
            disabled={busy}
            className="inline-flex w-full items-center justify-center gap-2 rounded-2xl border border-violet-400/30 bg-gradient-to-br from-violet-400/14 to-blue-500/10 px-4 py-2.5 text-sm font-semibold text-violet-50 transition hover:from-violet-400/18 hover:to-blue-500/12 disabled:opacity-45"
          >
            {indexing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Github className="h-4 w-4" />}
            Clone & index
          </motion.button>
        </CollapsibleSection>

        <CollapsibleSection title="Agents" icon={<Code2 className="h-4 w-4 text-blue-200" />} defaultOpen={false}>
          <div className="grid grid-cols-2 gap-2">
            {AGENTS.map((a) => {
              const active = agentId === a.id;
              return (
                <button
                  key={a.id}
                  type="button"
                  onClick={() => onAgentId(a.id)}
                  className={cn(
                    "rounded-2xl border px-3 py-2.5 text-left text-[12px] font-semibold transition",
                    active
                      ? "border-cyan-400/35 bg-gradient-to-br from-cyan-400/16 to-violet-500/10 text-slate-50 shadow-glow"
                      : "border-white/10 bg-white/[0.03] text-slate-200 hover:border-white/18 hover:bg-white/[0.05]",
                  )}
                >
                  {a.label}
                </button>
              );
            })}
          </div>
          <motion.button
            type="button"
            whileHover={{ y: -1 }}
            whileTap={{ scale: 0.99 }}
            onClick={onRunAgent}
            disabled={busy}
            className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-2xl border border-cyan-400/30 bg-gradient-to-br from-cyan-400/14 to-violet-500/10 px-4 py-2.5 text-sm font-semibold text-cyan-50 transition hover:from-cyan-400/18 hover:to-violet-500/12 disabled:opacity-45"
          >
            <ChevronRight className="h-4 w-4" />
            Run agent
          </motion.button>
        </CollapsibleSection>

        <div className="rounded-2xl border border-white/[0.08] bg-black/25 p-3">
          <div className="mb-2 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.26em] text-slate-400">
            <TerminalSquare className="h-3.5 w-3.5 text-violet-300" />
            Terminal
          </div>
          <div className="space-y-1.5 rounded-xl border border-white/[0.06] bg-black/40 p-3 font-mono text-[11px] leading-relaxed text-slate-300">
            <div>
              <span className="text-cyan-300">$</span> python -m app.cli ingest … --repo-id {repoId || "assistant"}
            </div>
            <div>
              <span className="text-cyan-300">$</span> uvicorn app.main:app --reload
            </div>
            <div>
              <span className="text-cyan-300">$</span> open /evaluation/dashboard
            </div>
          </div>
        </div>

        <div className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-slate-950/35 to-slate-950/10 p-3">
          <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.26em] text-slate-400">
            <Bot className="h-3.5 w-3.5 text-cyan-300" />
            Model rail
          </div>
          <div className="mt-2 text-sm text-slate-400">Answers stream from your local Ollama deployment via FastAPI.</div>
        </div>
      </div>
    </aside>
  );
}
