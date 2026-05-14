import type { AskMode } from "../types";
import { cn } from "../lib/cn";

const MODES: AskMode[] = ["Explain", "Trace", "Debug", "Summarize"];

interface ModeSegmentedProps {
  value: AskMode;
  onChange: (mode: AskMode) => void;
}

export function ModeSegmented({ value, onChange }: ModeSegmentedProps) {
  return (
    <div className="inline-flex rounded-2xl border border-white/10 bg-black/25 p-1 shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]">
      {MODES.map((m) => {
        const active = m === value;
        return (
          <button
            key={m}
            type="button"
            onClick={() => onChange(m)}
            className={cn(
              "relative rounded-xl px-3 py-2 text-[11px] font-semibold uppercase tracking-[0.16em] transition",
              active ? "text-slate-50" : "text-slate-400 hover:text-slate-200",
            )}
          >
            {active ? (
              <span className="absolute inset-0 rounded-xl bg-gradient-to-br from-cyan-400/20 via-blue-500/10 to-violet-500/20 shadow-[0_0_0_1px_rgba(34,211,238,0.22),0_12px_40px_rgba(34,211,238,0.12)]" />
            ) : null}
            <span className="relative">{m}</span>
          </button>
        );
      })}
    </div>
  );
}
