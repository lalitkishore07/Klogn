import type { Citation } from "../types";

const defaultOrigin = typeof window !== "undefined" ? window.location.origin : "";

export function getApiBase(): string {
  const raw = import.meta.env.VITE_API_BASE as string | undefined;
  if (raw && raw.trim()) return raw.replace(/\/$/, "");
  if (import.meta.env.DEV) return "";
  return defaultOrigin;
}

export interface HealthPayload {
  status: string;
  metrics?: {
    requests?: number;
    avg_latency_ms?: number;
    evaluation?: { count?: number; metrics?: { avg_hallucination_score?: number } };
  };
}

export async function fetchHealth(apiBase: string): Promise<HealthPayload> {
  const res = await fetch(`${apiBase}/health`);
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}

export async function fetchEvaluationSummary(apiBase: string): Promise<Record<string, unknown>> {
  const res = await fetch(`${apiBase}/evaluation/summary`);
  if (!res.ok) throw new Error("Evaluation summary failed");
  return res.json();
}

export interface IngestResult {
  repo_id: string;
  files_indexed: number;
  chunks_indexed: number;
}

export async function ingestRepo(
  apiBase: string,
  body: { repo_path: string; repo_id?: string | null; clone: boolean },
): Promise<IngestResult> {
  const res = await fetch(`${apiBase}/ingest`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      repo_path: body.repo_path,
      repo_id: body.repo_id || undefined,
      clone: body.clone,
    }),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Ingest failed (${res.status})`);
  }
  return res.json();
}

export interface AgentRunResult {
  name: string;
  output: string;
  data?: { citations?: Citation[] };
}

export async function runAgent(
  apiBase: string,
  agent: string,
  question: string,
  repoId: string,
): Promise<AgentRunResult> {
  const res = await fetch(`${apiBase}/agents/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ agent, question, repo_id: repoId }),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Agent failed (${res.status})`);
  }
  return res.json();
}

export interface StreamHandlers {
  onMetadata?: (payload: { metrics?: Record<string, number | string | undefined> }) => void;
  onToken?: (text: string) => void;
  onDone?: (payload: {
    answer: string;
    metrics?: Record<string, number | string | undefined>;
    model?: string;
    citations?: Citation[];
  }) => void;
  onError?: (message: string) => void;
}

export async function streamAsk(
  apiBase: string,
  repoId: string,
  question: string,
  topK: number,
  handlers: StreamHandlers,
): Promise<void> {
  const res = await fetch(`${apiBase}/ask/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo_id: repoId, question, top_k: topK, stream: true }),
  });
  if (!res.ok || !res.body) {
    throw new Error(`Ask stream failed (${res.status})`);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let eventName = "message";
  let dataLines: string[] = [];

  const flush = () => {
    if (!dataLines.length) {
      eventName = "message";
      return;
    }
    let parsed: Record<string, unknown> = {};
    try {
      parsed = JSON.parse(dataLines.join("\n")) as Record<string, unknown>;
    } catch {
      parsed = {};
    }
    if (eventName === "metadata") {
      handlers.onMetadata?.({ metrics: parsed.metrics as Record<string, number | string | undefined> | undefined });
    } else if (eventName === "token") {
      handlers.onToken?.(String(parsed.text ?? ""));
    } else if (eventName === "done") {
      handlers.onDone?.({
        answer: String(parsed.answer ?? ""),
        metrics: parsed.metrics as Record<string, number | string | undefined> | undefined,
        model: parsed.model as string | undefined,
        citations: (parsed.citations as Citation[]) ?? [],
      });
    } else if (eventName === "error") {
      handlers.onError?.(String(parsed.error ?? "Stream error"));
    }
    dataLines = [];
    eventName = "message";
  };

  for (;;) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
    let newlineIndex: number;
    while ((newlineIndex = buffer.indexOf("\n")) !== -1) {
      const rawLine = buffer.slice(0, newlineIndex).replace(/\r$/, "");
      buffer = buffer.slice(newlineIndex + 1);
      if (!rawLine) {
        flush();
        continue;
      }
      if (rawLine.startsWith("event:")) {
        eventName = rawLine.slice(6).trim() || "message";
      } else if (rawLine.startsWith("data:")) {
        dataLines.push(rawLine.slice(5).trimStart());
      }
    }
    if (done) {
      flush();
      break;
    }
  }
}
