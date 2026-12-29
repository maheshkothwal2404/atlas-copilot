import type { components } from "../types/api-schema";
import {
  API_BASE_URL,
  apiClient,
  getAuthorizationHeaders,
} from "./apiClient";

export type ChatApiResponse = components["schemas"]["AskResponse"];
export type AskRequest = components["schemas"]["AskRequest"];
export type DocumentsResponse = components["schemas"]["DocumentsResponse"];
export type IngestResponse = components["schemas"]["IngestResponse"];
export type ApiErrorKind = "client" | "server" | "network" | "stream";

type ChatStreamEvent =
  | { type: "token"; delta: string }
  | {
      type: "complete";
      citations: string[];
      sources: ChatApiResponse["sources"];
    }
  | { type: "error"; message: string; status?: number };

export class ChatApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly status?: number;

  constructor(
    message: string,
    kind: ApiErrorKind,
    status?: number,
  ) {
    super(message);
    this.kind = kind;
    this.status = status;
    this.name = "ChatApiError";
  }
}

type StreamCallbacks = {
  signal: AbortSignal;
  onToken: (delta: string) => void;
  onFirstToken: (latencyMs: number) => void;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function getDetail(payload: unknown): string | undefined {
  if (!isRecord(payload) || !("detail" in payload)) {
    return undefined;
  }

  if (typeof payload.detail === "string") {
    return payload.detail;
  }

  if (Array.isArray(payload.detail)) {
    const messages = payload.detail.flatMap((item) => {
      if (isRecord(item) && typeof item.msg === "string") {
        return [item.msg];
      }
      return [];
    });

    if (messages.length > 0) {
      return messages.join("; ");
    }
  }

  return undefined;
}

function createHttpError(
  status: number,
  payload: unknown,
  statusText: string,
): ChatApiError {
  const message =
    getDetail(payload) ||
    statusText ||
    `The API request failed with status ${status}.`;

  return new ChatApiError(
    message,
    status >= 500 ? "server" : "client",
    status,
  );
}

function parseStreamEvent(
  eventName: string,
  payload: unknown,
): ChatStreamEvent | null {
  if (eventName === "token") {
    if (!isRecord(payload) || typeof payload.delta !== "string") {
      throw new ChatApiError("The API sent an invalid token event.", "stream");
    }
    return { type: "token", delta: payload.delta };
  }

  if (eventName === "complete") {
    if (
      !isRecord(payload) ||
      !Array.isArray(payload.citations) ||
      !payload.citations.every((citation) => typeof citation === "string") ||
      !isSourceAttributionArray(payload.sources)
    ) {
      throw new ChatApiError(
        "The API sent an invalid completion event.",
        "stream",
      );
    }
    return {
      type: "complete",
      citations: payload.citations,
      sources: payload.sources,
    };
  }

  if (eventName === "error") {
    if (!isRecord(payload) || typeof payload.message !== "string") {
      throw new ChatApiError("The API sent an invalid error event.", "stream");
    }
    return {
      type: "error",
      message: payload.message,
      ...(typeof payload.status === "number" ? { status: payload.status } : {}),
    };
  }

  return null;
}

function isSourceAttributionArray(
  value: unknown,
): value is ChatApiResponse["sources"] {
  return (
    Array.isArray(value) &&
    value.every(
      (source) =>
        isRecord(source) &&
        typeof source.record_id === "string" &&
        typeof source.title === "string" &&
        typeof source.source === "string" &&
        typeof source.excerpt === "string",
    )
  );
}

async function readHttpError(response: Response): Promise<ChatApiError> {
  const body = await response.text();
  let payload: unknown = body;

  if (body) {
    try {
      payload = JSON.parse(body) as unknown;
    } catch (error) {
      if (!(error instanceof SyntaxError)) {
        throw error;
      }
    }
  }

  return createHttpError(response.status, payload, response.statusText);
}

export async function validateAccessToken(token: string): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/documents`, {
      headers: getAuthorizationHeaders(token),
    });
  } catch (error) {
    normalizeClientFailure(error);
  }

  if (!response.ok) {
    throw await readHttpError(response);
  }
}

function apiClientError(status: number, payload: unknown): ChatApiError {
  return createHttpError(status, payload, "");
}

function normalizeClientFailure(
  error: unknown,
  signal?: AbortSignal,
): never {
  if (signal?.aborted || isAbortError(error)) {
    throw error;
  }
  if (error instanceof TypeError) {
    throw new ChatApiError("Could not connect to the Atlas API.", "network");
  }
  throw error;
}

export async function getDocuments(
  signal?: AbortSignal,
): Promise<DocumentsResponse> {
  const result = await apiClient
    .GET("/documents", { signal })
    .catch((error: unknown) => normalizeClientFailure(error, signal));
  const { data, error, response } = result;

  if (error) {
    throw apiClientError(response.status, error);
  }

  if (!data) {
    throw new ChatApiError(
      "The API returned an empty documents response.",
      "server",
    );
  }

  return data;
}

export async function ingestDocuments(): Promise<IngestResponse> {
  const result = await apiClient
    .POST("/ingest", { body: { include_rest: false } })
    .catch((error: unknown) => normalizeClientFailure(error));
  const { data, error, response } = result;

  if (error) {
    throw apiClientError(response.status, error);
  }

  if (!data) {
    throw new ChatApiError(
      "The API returned an empty ingestion response.",
      "server",
    );
  }

  return data;
}

export async function streamChatMessage(
  question: string,
  callbacks: StreamCallbacks,
): Promise<ChatApiResponse> {
  const startedAt = performance.now();
  const requestBody: AskRequest = { question };
  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}/ask/stream`, {
      method: "POST",
      headers: {
        Accept: "text/event-stream",
        "Content-Type": "application/json",
        ...getAuthorizationHeaders(),
      },
      body: JSON.stringify(requestBody),
      signal: callbacks.signal,
    });
  } catch (error) {
    if (callbacks.signal.aborted || isAbortError(error)) {
      throw error;
    }
    throw new ChatApiError("Could not connect to the Atlas API.", "network");
  }

  if (!response.ok) {
    throw await readHttpError(response);
  }

  if (!response.headers.get("content-type")?.includes("text/event-stream")) {
    throw new ChatApiError(
      "The API response was not a server-sent event stream.",
      "stream",
      response.status,
    );
  }

  if (!response.body) {
    throw new ChatApiError(
      "The API returned an empty event stream.",
      "stream",
      response.status,
    );
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let answer = "";
  let citations: string[] = [];
  let sources: ChatApiResponse["sources"] = [];
  let completed = false;
  let firstTokenReceived = false;

  const processFrame = (frame: string) => {
    let eventName = "message";
    const dataLines: string[] = [];

    for (const line of frame.split("\n")) {
      if (line.startsWith(":")) {
        continue;
      }
      if (line.startsWith("event:")) {
        eventName = line.slice("event:".length).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice("data:".length).trimStart());
      }
    }

    if (dataLines.length === 0) {
      return;
    }

    let payload: unknown;
    try {
      payload = JSON.parse(dataLines.join("\n")) as unknown;
    } catch (error) {
      if (!(error instanceof SyntaxError)) {
        throw error;
      }
      throw new ChatApiError("The API sent malformed stream data.", "stream");
    }

    const event = parseStreamEvent(eventName, payload);
    if (!event) {
      return;
    }

    if (event.type === "token") {
      answer += event.delta;
      callbacks.onToken(event.delta);

      if (!firstTokenReceived && event.delta.length > 0) {
        firstTokenReceived = true;
        callbacks.onFirstToken(Math.round(performance.now() - startedAt));
      }
      return;
    }

    if (event.type === "complete") {
      citations = event.citations;
      sources = event.sources;
      completed = true;
      return;
    }

    const kind =
      event.status !== undefined && event.status < 500 ? "client" : "server";
    throw new ChatApiError(event.message, kind, event.status);
  };

  try {
    while (true) {
      const { done, value } = await reader.read();
      buffer += done ? decoder.decode() : decoder.decode(value, { stream: true });
      buffer = buffer.replace(/\r\n/g, "\n");
      const frames = buffer.split("\n\n");
      buffer = frames.pop() ?? "";

      for (const frame of frames) {
        processFrame(frame);
      }

      if (done) {
        if (buffer.trim()) {
          processFrame(buffer);
        }
        break;
      }
    }
  } catch (error) {
    if (error instanceof ChatApiError || callbacks.signal.aborted || isAbortError(error)) {
      throw error;
    }
    throw new ChatApiError(
      "The connection ended before the answer stream completed.",
      "network",
    );
  } finally {
    reader.releaseLock();
  }

  if (!completed) {
    throw new ChatApiError(
      "The answer stream ended before completion.",
      "stream",
    );
  }

  return { answer, citations, sources };
}

function isAbortError(error: unknown): boolean {
  return error instanceof Error && error.name === "AbortError";
}