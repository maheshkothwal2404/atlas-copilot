export type MessageRole = "user" | "assistant";

export type ChatMessageStatus =
  | "sending"
  | "streaming"
  | "sent"
  | "stopped"
  | "failed";

export type ChatMessage = {
  id: string;
  role: MessageRole;
  content: string;
  citations?: string[];
  sources?: {
    record_id: string;
    title: string;
    source: string;
    excerpt: string;
  }[];
  status: ChatMessageStatus;
  createdAt: Date;
};

export type ChatErrorKind =
  | "client"
  | "server"
  | "network"
  | "stream"
  | "unexpected";

export type ChatFailure = {
  kind: ChatErrorKind;
  message: string;
  status?: number;
};

export type ChatStatus =
  | "idle"
  | "connecting"
  | "streaming"
  | "complete"
  | "stopped"
  | "error";