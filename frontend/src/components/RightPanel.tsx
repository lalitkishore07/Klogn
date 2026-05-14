import { motion } from "framer-motion";
import { Braces, FileCode2, Gauge, Sparkles } from "lucide-react";
import type { Citation } from "@/lib/sse";

interface RightPanelProps {
  citations: Citation[];
  lastMetrics: Record<string, unknown> | null;
  loadingDetail: boolean;
}

export function RightPanel({ citations, lastMetrics, loadingDetail }: RightPanelProps) {
  const totalMs = lastMetrics?.total_ms;
  const retrievalMs = lastMetrics?.retrieval_ms;
  const genMs = lastMetrics?.generation_ms;
  const chunks = lastMetrics?.chunks_used;
  const model = lastMetrics?.model;

  return (
    <aside className="glass-panel hidden min-h-0 w-full min-w-[280px] max-w-[360px] flex-col overflow-hidden rounded-2xl xl:flex xl:rounded-3xl">
      <div className="border-b border-white/[0.06] px-4 py-3">
        <div className="text-[10px] font-bold uppercase tracking-[0.28em] text-slate-500">Context</div>
        <div className="mt-1 text-sm font-semibold text-slate-100">Retrieval inspector</div>
      </div>

      <div className="thin-scrollbar flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto p-3 sm:p-4">
        {loadingDetail ? (
          <div className="space-y-2">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-16 animate-pulse rounded-xl bg-white/[0.04]" style={{ animationDelay: `${i * 0.08}s` }} />
            ))}
          </div>
        ) : null}

        <div className="rounded-2xl border border-white/[0.07] bg-black/25 p-3">
          <div className="mb-2 flex items-center gap-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
            <Gauge className="h-3.5 w-3.5 text-cyan-300" />
            Last run
          </div>
          {!lastMetrics ? (
            <p className="text-xs text-slate-500">Send a question to see latency and chunk usage.</p>
          ) : (
            <dl className="grid grid-cols-2 gap-2 font-mono text-[11px] text-slate-300">
              <div className="rounded-lg border border-white/5 bg-white/[0.03] px-2 py-1.5">
                <dt className="text-slate-500">Total</dt>
                <dd className="text-slate-100">{String(totalMs ?? "—")} ms</dd>
              </div>
              <div className="rounded-lg border border-white/5 bg-white/[0.03] px-2 py-1.5">
                <dt className="text-slate-500">Retrieve</dt>
                <dd className="text-slate-100">{String(retrievalMs ?? "—")} ms</dd>
              </div>
              <div className="rounded-lg border border-white/5 bg-white/[0.03] px-2 py-1.5">
                <dt className="text-slate-500">Generate</dt>
                <dd className="text-slate-100">{String(genMs ?? "—")} ms</dd>
              </div>
              <div className="rounded-lg border border-white/5 bg-white/[0.03] px-2 py-1.5">
                <dt className="text-slate-500">Chunks</dt>
                <dd className="text-slate-100">{String(chunks ?? "—")}</dd>
              </div>
              {model ? (
                <div className="col-span-2 rounded-lg border border-violet-400/15 bg-violet-500/5 px-2 py-1.5">
                  <dt className="text-slate-500">Model</dt>
                  <dd className="truncate text-violet-100">{String(model)}</dd>
                </div>
              ) : null}
            </dl>
          )}
        </div>

        <div className="rounded-2xl border border-white/[0.07] bg-black/25 p-3">
          <div className="mb-2 flex items-center gap-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
            <FileCode2 className="h-3.5 w-3.5 text-violet-300" />
            Citations ({citations.length})
          </div>
          {citations.length === 0 ? (
            <p className="text-xs text-slate-500">Citations from the latest answer appear here.</p>
          ) : (
            <ul className="space-y-2">
              {citations.slice(0, 12).map((c, idx) => (
                <motion.li
                  key={`${c.path}-${c.start_line}-${idx}`}
                  initial={{ opacity: 0, x: 8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: idx * 0.04 }}
                  className="rounded-xl border border-white/[0.06] bg-white/[0.03] p-2.5"
                >
                  <div className="flex items-start gap-2">
                    <Braces className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-cyan-400/80" />
                    <div className="min-w-0 flex-1">
                      <div className="truncate font-mono text-[11px] text-cyan-100/90">{c.path}</div>
                      <div className="mt-0.5 font-mono text-[10px] text-slate-500">
                        L{c.start_line}–{c.end_line}
                        {c.symbol ? ` · ${c.symbol}` : ""}
                        {c.score != null ? ` · ${c.score.toFixed(3)}` : ""}
                      </div>
                      {c.preview ? (
                        <pre className="mt-2 max-h-24 overflow-hidden text-[10px] leading-relaxed text-slate-400 line-clamp-4 whitespace-pre-wrap">
                          {c.preview}
                        </pre>
                      ) : null}
                    </div>
                  </div>
                </motion.li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-2xl border border-dashed border-white/10 bg-gradient-to-br from-cyan-500/[0.04] to-violet-500/[0.05] p-3">
          <div className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-wider text-slate-500">
            <Sparkles className="h-3.5 w-3.5 text-amber-200/80" />
            Tip
          </div>
          <p className="mt-2 text-xs leading-relaxed text-slate-400">
            Index the repo from the left rail, then ask narrow questions for tighter citations and lower latency.
          </p>
        </div>
      </div>
    </aside>
  );
}
