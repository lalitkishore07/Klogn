export type ChatRole = "user" | "assistant" | "system";

export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  streaming?: boolean;
  createdAt: number;
}

export interface Citation {
  path: string;
  file_name: string;
  start_line: number;
  end_line: number;
  symbol?: string | null;
  score?: number | null;
  preview: string;
}

export type AskMode = "Explain" | "Trace" | "Debug" | "Summarize";

export const MODE_PREFIX: Record<AskMode, string> = {
  Explain: "Explain this repository or selection in a clear, code-focused way.\n\n",
  Trace: "Trace the control flow and mention key files and functions.\n\n",
  Debug: "Find bugs, failure points, and risky code paths.\n\n",
  Summarize: "Summarize the repo architecture and major modules.\n\n",
};
