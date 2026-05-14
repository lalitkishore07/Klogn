import { AnimatePresence, motion } from "framer-motion";
import { Bot, Terminal, User } from "lucide-react";
import { MarkdownBody } from "./MarkdownBody";
import type { ChatMessage } from "@/lib/sse";

function formatTime(ts: number) {
  return new Date(ts).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

interface ChatThreadProps {
  messages: ChatMessage[];
}

export function ChatThread({ messages }: ChatThreadProps) {
  return (
    <div className="thin-scrollbar flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-1 py-2 sm:px-2">
      <AnimatePresence initial={false}>
        {messages.map((m) => (
          <motion.article
            key={m.id}
            layout
            initial={{ opacity: 0, y: 14, filter: "blur(4px)" }}
            animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.32, ease: [0.16, 1, 0.3, 1] }}
            className={`flex max-w-[min(880px,100%)] flex-col gap-1 ${m.role === "user" ? "ml-auto items-end" : "mr-auto items-start"}`}
          >
            <div
              className={`flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.2em] ${
                m.role === "user" ? "text-cyan-200/80" : m.role === "system" ? "text-slate-500" : "text-violet-200/80"
              }`}
            >
              {m.role === "user" ? (
                <User className="h-3.5 w-3.5" />
              ) : m.role === "system" ? (
                <Terminal className="h-3.5 w-3.5" />
              ) : (
                <Bot className="h-3.5 w-3.5" />
              )}
              <span>{m.role === "user" ? "You" : m.role === "system" ? "System" : "Assistant"}</span>
              <span className="font-mono font-normal normal-case tracking-normal text-slate-600">{formatTime(m.createdAt)}</span>
              {m.streaming ? (
                <span className="ml-1 inline-flex h-2 w-2 rounded-full bg-cyan-400 shadow-[0_0_12px_rgba(34,211,238,0.7)] animate-pulse-ring" />
              ) : null}
            </div>

            <div
              className={`relative w-full overflow-hidden rounded-2xl border px-4 py-3 sm:rounded-3xl sm:px-5 sm:py-4 ${
                m.role === "user"
                  ? "border-cyan-400/20 bg-gradient-to-br from-cyan-500/[0.12] to-slate-950/50 shadow-[0_12px_40px_rgba(0,0,0,0.35)]"
                  : m.role === "system"
                    ? "border-white/10 bg-white/[0.04]"
                    : "border-violet-400/20 bg-gradient-to-br from-violet-500/[0.08] to-slate-950/55 shadow-[0_16px_50px_rgba(0,0,0,0.4)]"
              } ${m.streaming && m.role === "assistant" ? "shadow-glow" : ""}`}
            >
              <div className="pointer-events-none absolute inset-0 bg-gradient-to-br from-cyan-400/[0.04] via-transparent to-violet-500/[0.05]" />
              <div className="relative">
                {m.streaming && m.role === "assistant" ? (
                  <div className="relative min-h-[1.5rem] overflow-hidden">
                    <div className="whitespace-pre-wrap break-words text-[15px] leading-7 text-slate-100">
                      {m.content || "Thinking…"}
                    </div>
                    <span className="ml-0.5 inline-block h-[1.05em] w-2 translate-y-0.5 rounded-full bg-gradient-to-b from-cyan-300 to-violet-400 align-middle shadow-[0_0_10px_rgba(34,211,238,0.6)] animate-pulse" />
                    <motion.div
                      className="pointer-events-none absolute inset-0 bg-gradient-to-r from-transparent via-cyan-400/10 to-transparent"
                      initial={{ x: "-60%" }}
                      animate={{ x: "120%" }}
                      transition={{ duration: 1.8, repeat: Infinity, ease: "linear" }}
                    />
                  </div>
                ) : m.role === "user" || m.role === "system" ? (
                  <p className="whitespace-pre-wrap text-[15px] leading-7 text-slate-100">{m.content}</p>
                ) : (
                  <MarkdownBody text={m.content} />
                )}
              </div>
            </div>
          </motion.article>
        ))}
      </AnimatePresence>
    </div>
  );
}
