import { motion } from "framer-motion";
import { Activity, ExternalLink, Github, LayoutDashboard, Sparkles } from "lucide-react";

interface TopStripProps {
  appName: string;
  backendOk: boolean;
  statusLine: string;
  modelLine: string;
  streaming: boolean;
}

export function TopStrip({ appName, backendOk, statusLine, modelLine, streaming }: TopStripProps) {
  const origin = typeof window !== "undefined" ? window.location.origin : "";

  return (
    <header className="glass-panel relative z-10 flex flex-shrink-0 flex-col gap-3 rounded-2xl px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-5">
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan-400/35 to-transparent" />
      <div className="flex items-center gap-3">
        <div className="relative flex h-10 w-10 items-center justify-center rounded-2xl border border-cyan-400/25 bg-gradient-to-br from-cyan-400/15 to-violet-500/10 shadow-glow">
          <Sparkles className="h-5 w-5 text-accent-cyan" />
          {streaming ? (
            <span className="absolute -right-0.5 -top-0.5 flex h-2.5 w-2.5">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-cyan-400 opacity-60" />
              <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-cyan-300 shadow-[0_0_12px_rgba(34,211,238,0.8)]" />
            </span>
          ) : null}
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h1 className="bg-gradient-to-r from-white via-slate-100 to-slate-400 bg-clip-text text-xl font-extrabold tracking-tight text-transparent sm:text-2xl">
              {appName}
            </h1>
            <span className="hidden rounded-full border border-white/10 bg-white/[0.04] px-2 py-0.5 font-mono text-[10px] font-medium uppercase tracking-wider text-slate-500 sm:inline">
              local
            </span>
          </div>
          <p className="mt-0.5 max-w-xl text-xs text-slate-500 sm:text-[13px]">
            RAG over your repo · Ollama · citations · agents
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <motion.span
          layout
          className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-[11px] font-semibold ${
            backendOk
              ? "border-emerald-400/25 bg-emerald-400/10 text-emerald-100"
              : "border-rose-400/25 bg-rose-500/10 text-rose-100"
          }`}
        >
          <span
            className={`h-2 w-2 rounded-full ${backendOk ? "bg-emerald-400 shadow-[0_0_12px_rgba(52,211,153,0.6)]" : "bg-rose-400"}`}
          />
          {backendOk ? "Backend online" : "Backend offline"}
        </motion.span>
        <span className="inline-flex max-w-[200px] items-center gap-1.5 truncate rounded-full border border-white/10 bg-white/[0.04] px-3 py-1.5 font-mono text-[11px] text-slate-300 sm:max-w-xs">
          <Activity className="h-3.5 w-3.5 flex-shrink-0 text-accent-blue" />
          <span className="truncate">{statusLine}</span>
        </span>
        <span className="hidden rounded-full border border-violet-400/20 bg-violet-500/10 px-3 py-1.5 font-mono text-[11px] text-violet-100 lg:inline">
          {modelLine}
        </span>
        <a
          href={`${origin}/repos`}
          className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.04] px-3 py-1.5 text-[11px] font-semibold text-slate-200 transition hover:border-cyan-400/30 hover:bg-cyan-400/10 hover:text-white"
        >
          <Github className="h-3.5 w-3.5 text-accent-cyan" />
          Repos
          <ExternalLink className="h-3 w-3 opacity-50" />
        </a>
        <a
          href={`${origin}/evaluation/dashboard`}
          className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.04] px-3 py-1.5 text-[11px] font-semibold text-slate-200 transition hover:border-violet-400/30 hover:bg-violet-500/10 hover:text-white"
        >
          <LayoutDashboard className="h-3.5 w-3.5 text-accent-violet" />
          Eval
        </a>
      </div>
    </header>
  );
}
