export type ChatRole = "user" | "assistant" | "system";

/** One row in the chat transcript */
export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  streaming?: boolean;
  createdAt: number;
}

export interface Citation {
  path: string;
  file_name?: string;
  start_line: number;
  end_line: number;
  symbol?: string | null;
  score?: number | null;
  preview?: string;
}

export interface StreamDonePayload {
  answer: string;
  metrics: Record<string, unknown>;
  model?: string;
  citations: Citation[];
}

export async function consumeAskStream(
  apiBase: string,
  body: { repo_id: string; question: string; top_k: number },
  handlers: {
    onMetadata?: (data: Record<string, unknown>) => void;
    onToken?: (text: string) => void;
    onDone?: (payload: StreamDonePayload) => void;
    onError?: (message: string) => void;
  },
): Promise<void> {
  const response = await fetch(`${apiBase}/ask/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...body, stream: true }),
  });

  if (!response.ok || !response.body) {
    throw new Error(`Ask failed: ${response.status}`);
  }

  const reader = response.body.getReader();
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
      handlers.onMetadata?.(parsed);
    } else if (eventName === "token") {
      const text = typeof parsed.text === "string" ? parsed.text : "";
      handlers.onToken?.(text);
    } else if (eventName === "done") {
      const payload = parsed as unknown as StreamDonePayload;
      handlers.onDone?.(payload);
    } else if (eventName === "error") {
      handlers.onError?.(String(parsed.error ?? "Unknown error"));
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
