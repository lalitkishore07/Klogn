import { Github, LayoutDashboard, Sparkles } from "lucide-react";
import { motion } from "framer-motion";
import { cn } from "../lib/cn";

interface TopBarProps {
  appName: string;
  backendOnline: boolean;
  statusLine: string;
}

export function TopBar({ appName, backendOnline, statusLine }: TopBarProps) {
  return (
    <header className="glass-panel relative overflow-hidden rounded-[22px] px-5 py-4">
      <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-cyan-400/[0.06] via-transparent to-violet-400/[0.07]" />
      <div className="relative flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="min-w-0">
          <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.32em] text-slate-400">
            <span
              className={cn(
                "inline-flex h-2.5 w-2.5 rounded-full",
                backendOnline ? "bg-emerald-400 shadow-[0_0_18px_rgba(52,211,153,0.55)]" : "bg-rose-400 shadow-[0_0_18px_rgba(251,113,133,0.45)]",
              )}
            />
            AI engineering workspace
          </div>
          <div className="mt-2 flex flex-wrap items-end gap-3">
            <div className="truncate text-3xl font-extrabold tracking-tight text-slate-50 lg:text-[34px]">{appName}</div>
            <motion.div
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-[11px] text-slate-300"
            >
              <Sparkles className="h-3.5 w-3.5 text-violet-300" />
              <span className="max-w-[520px] truncate">{statusLine}</span>
            </motion.div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <a
            href="/repos"
            className="inline-flex items-center gap-2 rounded-full border border-cyan-400/25 bg-cyan-400/10 px-3.5 py-2 text-[11px] font-semibold text-cyan-50 transition hover:bg-cyan-400/14"
          >
            <Github className="h-4 w-4" />
            Repo hub
          </a>
          <a
            href="/evaluation/dashboard"
            className="inline-flex items-center gap-2 rounded-full border border-violet-400/25 bg-violet-400/10 px-3.5 py-2 text-[11px] font-semibold text-violet-50 transition hover:bg-violet-400/14"
          >
            <LayoutDashboard className="h-4 w-4" />
            Evaluation
          </a>
          <a
            href="/docs"
            className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.04] px-3.5 py-2 text-[11px] font-semibold text-slate-200 transition hover:bg-white/[0.07]"
          >
            API docs
          </a>
        </div>
      </div>
    </header>
  );
}
