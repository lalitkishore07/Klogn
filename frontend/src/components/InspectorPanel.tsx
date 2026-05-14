import { Activity, Cpu, FileCode2, Gauge, Sparkles } from "lucide-react";
import { motion } from "framer-motion";
import type { ReactNode } from "react";
import type { Citation } from "../types";
import { cn } from "../lib/cn";

interface InspectorPanelProps {
  citations: Citation[];
  lastMetrics?: Record<string, string | number | undefined> | null;
  lastModel?: string | null;
  agentLog: string[];
  busy: boolean;
}

function Chip({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-300",
        className,
      )}
    >
      {children}
    </span>
  );
}

export function InspectorPanel({ citations, lastMetrics, lastModel, agentLog, busy }: InspectorPanelProps) {
  return (
    <aside className="glass-panel flex min-h-0 flex-col rounded-[22px]">
      <div className="border-b border-white/[0.06] px-4 py-3">
        <div className="text-[10px] font-semibold uppercase tracking-[0.28em] text-slate-400">Inspector</div>
        <div className="mt-1 text-sm font-semibold text-slate-100">Context & signals</div>
      </div>

      <div className="thin-scrollbar flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-4">
        <div className="flex flex-wrap gap-2">
          <Chip className="border-cyan-400/20 text-cyan-100">
            <Cpu className="h-3.5 w-3.5 text-cyan-300" />
            {lastModel ? String(lastModel) : "Model"}
          </Chip>
          <Chip className="border-violet-400/20 text-violet-100">
            <Gauge className="h-3.5 w-3.5 text-violet-300" />
            {lastMetrics?.total_ms != null ? `${lastMetrics.total_ms} ms` : "Latency"}
          </Chip>
          <Chip className="border-blue-400/20 text-blue-100">
            <FileCode2 className="h-3.5 w-3.5 text-blue-300" />
            {lastMetrics?.chunks_used != null ? `${lastMetrics.chunks_used} chunks` : "Retrieval"}
          </Chip>
        </div>

        <div className="rounded-2xl border border-white/[0.08] bg-black/25 p-3">
          <div className="mb-2 flex items-center justify-between gap-2">
            <div className="text-[10px] font-semibold uppercase tracking-[0.26em] text-slate-400">Citations</div>
            {busy ? (
              <motion.span
                className="h-2 w-2 rounded-full bg-cyan-300"
                animate={{ opacity: [0.35, 1, 0.35] }}
                transition={{ duration: 1.1, repeat: Infinity }}
              />
            ) : null}
          </div>
          {citations.length ? (
            <div className="space-y-2">
              {citations.slice(0, 8).map((c, idx) => (
                <div
                  key={`${c.path}-${c.start_line}-${idx}`}
                  className="rounded-xl border border-white/[0.06] bg-white/[0.03] p-2.5"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="truncate font-mono text-[11px] text-slate-200">{c.file_name}</div>
                      <div className="mt-1 font-mono text-[10px] text-slate-500">
                        {c.path}:{c.start_line}-{c.end_line}
                        {c.symbol ? ` · ${c.symbol}` : ""}
                      </div>
                    </div>
                    {c.score != null ? (
                      <div className="shrink-0 rounded-full border border-cyan-400/20 bg-cyan-400/10 px-2 py-0.5 font-mono text-[10px] text-cyan-100">
                        {Number(c.score).toFixed(2)}
                      </div>
                    ) : null}
                  </div>
                  {c.preview ? (
                    <pre className="mt-2 max-h-28 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-white/[0.06] bg-black/30 p-2 font-mono text-[10px] leading-relaxed text-slate-300">
                      {c.preview}
                    </pre>
                  ) : null}
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-slate-500">Citations appear after a grounded answer completes.</div>
          )}
        </div>

        <div className="rounded-2xl border border-white/[0.08] bg-black/25 p-3">
          <div className="mb-2 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.26em] text-slate-400">
            <Sparkles className="h-3.5 w-3.5 text-violet-300" />
            Agent console
          </div>
          <div className="space-y-2">
            {agentLog.slice(0, 6).map((line, i) => (
              <div key={`${i}-${line.slice(0, 24)}`} className="rounded-xl border border-white/[0.06] bg-white/[0.03] px-3 py-2 font-mono text-[11px] text-slate-300">
                {line}
              </div>
            ))}
            {!agentLog.length ? <div className="text-sm text-slate-500">Run an agent from the left rail.</div> : null}
          </div>
        </div>

        <div className="rounded-2xl border border-white/[0.08] bg-gradient-to-br from-slate-950/40 to-slate-950/10 p-3">
          <div className="mb-2 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.26em] text-slate-400">
            <Activity className="h-3.5 w-3.5 text-emerald-300" />
            Last metrics
          </div>
          <pre className="max-h-40 overflow-auto whitespace-pre-wrap break-words rounded-xl border border-white/[0.06] bg-black/35 p-3 font-mono text-[10px] leading-relaxed text-slate-300">
            {lastMetrics ? JSON.stringify(lastMetrics, null, 2) : "{}"}
          </pre>
        </div>
      </div>
    </aside>
  );
}
