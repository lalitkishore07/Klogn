import { AnimatePresence, motion } from "framer-motion";
import { Bot, TerminalSquare, UserRound } from "lucide-react";
import { MarkdownBody } from "./MarkdownBody";
import type { ChatMessage } from "../types";
import { cn } from "../lib/cn";

function formatTime(ts: number) {
  try {
    return new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" }).format(new Date(ts));
  } catch {
    return "";
  }
}

export function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  const isSystem = message.role === "system";

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 14, scale: 0.985 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: -10 }}
      transition={{ duration: 0.26, ease: [0.22, 1, 0.36, 1] }}
      className={cn("flex w-full", isUser ? "justify-end" : "justify-start")}
    >
      <div
        className={cn(
          "relative max-w-[min(92%,860px)] overflow-hidden rounded-[18px] border px-4 py-3.5 shadow-[0_18px_60px_rgba(0,0,0,0.35)] backdrop-blur-2xl",
          isUser
            ? "border-cyan-400/25 bg-gradient-to-br from-cyan-500/10 via-slate-950/35 to-slate-950/25"
            : isSystem
              ? "border-white/10 bg-white/[0.04]"
              : "border-violet-400/20 bg-gradient-to-br from-violet-500/10 via-slate-950/35 to-slate-950/25",
          message.streaming ? "shadow-glow" : "",
        )}
      >
        {message.streaming ? (
          <span className="pointer-events-none absolute inset-0 overflow-hidden rounded-[18px]">
            <span className="absolute -left-1/2 top-0 h-full w-1/2 bg-gradient-to-r from-transparent via-cyan-400/10 to-transparent animate-shimmer" />
          </span>
        ) : null}

        <div className="relative flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.28em] text-slate-400">
            {isUser ? (
              <UserRound className="h-3.5 w-3.5 text-cyan-200" />
            ) : isSystem ? (
              <TerminalSquare className="h-3.5 w-3.5 text-slate-300" />
            ) : (
              <Bot className="h-3.5 w-3.5 text-violet-200" />
            )}
            <span className="text-slate-200">{isUser ? "You" : isSystem ? "System" : "Assistant"}</span>
            {message.streaming ? (
              <span className="ml-1 inline-flex h-2 w-2 rounded-full bg-cyan-300 shadow-[0_0_18px_rgba(34,211,238,0.65)] animate-pulseGlow" />
            ) : null}
          </div>
          <div className="font-mono text-[10px] text-slate-500">{formatTime(message.createdAt)}</div>
        </div>

        <div className="relative mt-3">
          {message.streaming ? (
            <div className="whitespace-pre-wrap break-words text-[14.5px] leading-7 text-slate-100">
              {message.content || "Thinking"}
              <span className="typing-cursor ml-1 inline-block h-[1.05em] w-2 translate-y-[2px] rounded-full bg-gradient-to-b from-cyan-300 to-violet-400 align-middle shadow-[0_0_12px_rgba(34,211,238,0.45)] animate-pulse" />
            </div>
          ) : isUser || isSystem ? (
            <div className="whitespace-pre-wrap break-words text-[14.5px] leading-7 text-slate-100">{message.content}</div>
          ) : (
            <MarkdownBody text={message.content} />
          )}
        </div>
      </div>
    </motion.div>
  );
}

export function MessageList({ messages }: { messages: ChatMessage[] }) {
  return (
    <div className="flex flex-col gap-4">
      <AnimatePresence initial={false}>
        {messages.map((m) => (
          <MessageBubble key={m.id} message={m} />
        ))}
      </AnimatePresence>
    </div>
  );
}
