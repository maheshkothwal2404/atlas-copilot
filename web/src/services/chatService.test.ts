import { afterEach, describe, expect, it, vi } from "vitest";

import { getDocuments, streamChatMessage } from "./chatService";

const encoder = new TextEncoder();

function createSseResponse(chunks: string[], status = 200): Response {
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(encoder.encode(chunk));
      }
      controller.close();
    },
  });

  return new Response(body, {
    status,
    headers: { "content-type": "text/event-stream" },
  });
}

function callbacks() {
  return {
    signal: new AbortController().signal,
    onToken: vi.fn(),
    onFirstToken: vi.fn(),
  };
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("streamChatMessage", () => {
  it("parses split SSE frames and returns citations after streaming tokens", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        createSseResponse([
          'event: token\r',
          '\ndata: {"delta":"A streamed "}\r\n\r\n',
          'event: token\ndata: {"delta":"answer [doc-1]"}\n\n',
          'event: complete\ndata: {"citations":["doc-1"],"sources":[{"record_id":"doc-1","title":"Password Reset","source":"markdown","excerpt":"Use the reset link."}]}\n\n',
        ]),
      ),
    );
    const handlers = callbacks();

    await expect(
      streamChatMessage("Question", handlers),
    ).resolves.toEqual({
      answer: "A streamed answer [doc-1]",
      citations: ["doc-1"],
      sources: [
        {
          record_id: "doc-1",
          title: "Password Reset",
          source: "markdown",
          excerpt: "Use the reset link.",
        },
      ],
    });
    expect(handlers.onToken).toHaveBeenNthCalledWith(1, "A streamed ");
    expect(handlers.onToken).toHaveBeenNthCalledWith(
      2,
      "answer [doc-1]",
    );
    expect(handlers.onFirstToken).toHaveBeenCalledWith(expect.any(Number));
  });

  it("preserves received tokens and reports an upstream stream error", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        createSseResponse([
          'event: token\ndata: {"delta":"partial"}\n\n',
          'event: error\ndata: {"status":502,"message":"Upstream failed"}\n\n',
        ]),
      ),
    );
    const handlers = callbacks();

    await expect(streamChatMessage("Question", handlers)).rejects.toMatchObject({
      kind: "server",
      status: 502,
      message: "Upstream failed",
    });
    expect(handlers.onToken).toHaveBeenCalledWith("partial");
  });

  it("classifies a pre-stream client error by HTTP status", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Ingest documents first." }), {
          status: 409,
          statusText: "Conflict",
          headers: { "content-type": "application/json" },
        }),
      ),
    );

    await expect(
      streamChatMessage("Question", callbacks()),
    ).rejects.toMatchObject({
      kind: "client",
      status: 409,
      message: "Ingest documents first.",
    });
  });

  it("classifies a failed fetch as a network error", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));

    await expect(
      streamChatMessage("Question", callbacks()),
    ).rejects.toMatchObject({
      kind: "network",
      message: "Could not connect to the Atlas API.",
    });
  });

  it("classifies document-query network failures for query retry handling", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));

    await expect(getDocuments()).rejects.toMatchObject({
      kind: "network",
      message: "Could not connect to the Atlas API.",
    });
  });
});
