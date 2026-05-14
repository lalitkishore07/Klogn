import { Loader2, Send } from "lucide-react";
import { motion } from "framer-motion";
import { useEffect, useRef } from "react";
import { cn } from "../lib/cn";

interface ComposerProps {
  value: string;
  onChange: (v: string) => void;
  onSend: () => void;
  disabled?: boolean;
  busy?: boolean;
  quickPrompts: { title: string; prompt: string }[];
}

export function Composer({ value, onChange, onSend, disabled, busy, quickPrompts }: ComposerProps) {
  const ref = useRef<HTMLTextAreaElement | null>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "0px";
    const max = 8 * 24 + 28;
    const next = Math.min(el.scrollHeight, max);
    el.style.height = `${Math.max(next, 52)}px`;
  }, [value]);

  return (
    <div className="rounded-[22px] border border-white/10 bg-gradient-to-t from-slate-950/85 via-slate-950/55 to-slate-950/25 p-4 shadow-[0_-24px_80px_rgba(0,0,0,0.35)] backdrop-blur-2xl">
      <div className="mb-3 flex flex-wrap gap-2">
        {quickPrompts.map((q) => (
          <button
            key={q.title}
            type="button"
            onClick={() => onChange(q.prompt)}
            className="rounded-full border border-white/10 bg-white/[0.04] px-3.5 py-1.5 text-[11px] font-semibold text-slate-200 transition hover:border-cyan-400/35 hover:bg-cyan-400/10 hover:text-slate-50"
          >
            {q.title}
          </button>
        ))}
      </div>

      <div className="flex items-end gap-3">
        <div className="relative min-w-0 flex-1">
          <textarea
            ref={ref}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            onKeyDown={(e) => {
              if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
                e.preventDefault();
                if (!disabled && !busy) onSend();
              }
            }}
            rows={2}
            placeholder="Ask about architecture, trace a flow, debug an edge case…"
            className={cn(
              "w-full resize-none rounded-[16px] border border-white/10 bg-black/30 px-4 py-3 text-[14.5px] leading-6 text-slate-100 outline-none transition placeholder:text-slate-500",
              "focus:border-cyan-400/45 focus:bg-cyan-400/[0.06] focus:shadow-[0_0_0_3px_rgba(34,211,238,0.12),0_18px_60px_rgba(34,211,238,0.10)]",
            )}
          />
        </div>

        <motion.button
          type="button"
          whileHover={{ y: -1, scale: 1.03 }}
          whileTap={{ scale: 0.97 }}
          onClick={onSend}
          disabled={disabled || busy}
          className={cn(
            "inline-flex h-[52px] w-[52px] items-center justify-center rounded-2xl border border-cyan-400/35",
            "bg-gradient-to-br from-cyan-400/18 to-blue-500/10 text-cyan-50 shadow-[0_0_28px_rgba(34,211,238,0.22)]",
            "transition hover:from-cyan-400/24 hover:to-blue-500/14 hover:shadow-[0_0_36px_rgba(34,211,238,0.28)]",
            "disabled:cursor-not-allowed disabled:opacity-45 disabled:shadow-none",
          )}
          aria-label="Send"
        >
          {busy ? <Loader2 className="h-5 w-5 animate-spin" /> : <Send className="h-5 w-5" />}
        </motion.button>
      </div>

      <div className="mt-3 flex items-center justify-between gap-3 text-[11px] text-slate-500">
        <div className="flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-emerald-400/90 shadow-[0_0_16px_rgba(52,211,153,0.45)]" />
          <span>Streaming from your local model when available</span>
        </div>
        <div className="font-mono text-slate-600">⌘/Ctrl + Enter</div>
      </div>
    </div>
  );
}
