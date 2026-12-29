import type { PropsWithChildren } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import * as chatService from "../services/chatService";
import { ChatApiError, type ChatApiResponse } from "../services/chatService";
import { useChat } from "./useChat";

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });

  return function Wrapper({ children }: PropsWithChildren) {
    return (
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    );
  };
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("useChat", () => {
  it("keeps partial output after failure and retries in a new assistant message", async () => {
    vi.spyOn(chatService, "getDocuments").mockResolvedValue({
      total_records: 1,
      records: [],
    });
    vi.spyOn(chatService, "streamChatMessage")
      .mockImplementationOnce(async (_question, handlers) => {
        handlers.onToken("partial answer");
        throw new ChatApiError("Upstream failed.", "server", 502);
      })
      .mockResolvedValueOnce({
        answer: "Complete answer.",
        citations: ["doc-1"],
        sources: [
          {
            record_id: "doc-1",
            title: "Password reset",
            source: "markdown",
            excerpt: "Use the reset link.",
          },
        ],
      });

    const { result } = renderHook(() => useChat(), {
      wrapper: createWrapper(),
    });

    act(() => result.current.sendMessage("Summarize the tickets."));
    await waitFor(() => expect(result.current.error?.status).toBe(502));

    expect(result.current.messages[1]).toMatchObject({
      content: "partial answer",
      status: "failed",
    });
    expect(result.current.canRetry).toBe(true);

    act(() => result.current.retryLastMessage());
    await waitFor(() =>
      expect(result.current.messages.at(-1)?.status).toBe("sent"),
    );

    expect(result.current.messages[1].content).toBe("partial answer");
    expect(result.current.messages[2]).toMatchObject({
      content: "Complete answer.",
      citations: ["doc-1"],
      sources: [
        {
          record_id: "doc-1",
          title: "Password reset",
          source: "markdown",
          excerpt: "Use the reset link.",
        },
      ],
      status: "sent",
    });
  });

  it("aborts an active stream when the chat component unmounts", async () => {
    vi.spyOn(chatService, "getDocuments").mockResolvedValue({
      total_records: 1,
      records: [],
    });
    let streamSignal: AbortSignal | undefined;
    vi.spyOn(chatService, "streamChatMessage").mockImplementation(
      (_question, handlers) => {
        streamSignal = handlers.signal;
        return new Promise<ChatApiResponse>((_resolve, reject) => {
          handlers.signal.addEventListener(
            "abort",
            () => reject(new DOMException("Aborted", "AbortError")),
            { once: true },
          );
        });
      },
    );

    const { result, unmount } = renderHook(() => useChat(), {
      wrapper: createWrapper(),
    });
    act(() => result.current.sendMessage("Question"));
    await waitFor(() => expect(streamSignal).toBeDefined());

    unmount();

    expect(streamSignal?.aborted).toBe(true);
  });

  it("stops generation while preserving the partial answer", async () => {
    vi.spyOn(chatService, "getDocuments").mockResolvedValue({
      total_records: 1,
      records: [],
    });
    vi.spyOn(chatService, "streamChatMessage").mockImplementation(
      (_question, handlers) => {
        handlers.onToken("partial answer");
        handlers.onFirstToken(12);
        return new Promise<ChatApiResponse>((_resolve, reject) => {
          handlers.signal.addEventListener(
            "abort",
            () => reject(new DOMException("Aborted", "AbortError")),
            { once: true },
          );
        });
      },
    );

    const { result } = renderHook(() => useChat(), {
      wrapper: createWrapper(),
    });
    act(() => result.current.sendMessage("Question"));
    await waitFor(() =>
      expect(result.current.statusMessage).toContain("first token"),
    );

    act(() => result.current.stopGeneration());
    await waitFor(() =>
      expect(result.current.statusMessage).toContain("stopped"),
    );

    expect(result.current.messages[1]).toMatchObject({
      content: "partial answer",
      status: "stopped",
    });
    expect(result.current.canRetry).toBe(true);
  });
});
