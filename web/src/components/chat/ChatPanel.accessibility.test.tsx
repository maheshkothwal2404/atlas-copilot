import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import axe from "axe-core";
import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import * as chatService from "../../services/chatService";
import type { ChatApiResponse } from "../../services/chatService";
import ChatPanel from "./ChatPanel";

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("streaming chat accessibility", () => {
  it("passes a WCAG audit while a streamed answer is being announced", async () => {
    vi.spyOn(chatService, "getDocuments").mockResolvedValue({
      total_records: 1,
      records: [],
    });

    let finishStream: (() => void) | undefined;
    vi.spyOn(chatService, "streamChatMessage").mockImplementation(
      (_question, handlers) => {
        handlers.onToken("A streamed answer");
        handlers.onFirstToken(10);
        return new Promise<ChatApiResponse>((resolve, reject) => {
          finishStream = () =>
            resolve({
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
          handlers.signal.addEventListener(
            "abort",
            () => reject(new DOMException("Aborted", "AbortError")),
            { once: true },
          );
        });
      },
    );

    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
    });
    const { container } = render(
      <QueryClientProvider client={queryClient}>
        <main>
          <ChatPanel />
        </main>
      </QueryClientProvider>,
    );

    fireEvent.change(
      screen.getByRole("textbox", { name: "Ask Atlas Copilot a question" }),
      { target: { value: "Summarize the tickets." } },
    );
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    const conversation = await screen.findByRole("log", {
      name: "Conversation",
    });
    await waitFor(() =>
      expect(conversation).toHaveTextContent("A streamed answer"),
    );
    expect(conversation).toHaveAttribute("aria-live", "polite");

    const audit = await axe.run(container, {
      runOnly: {
        type: "tag",
        values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"],
      },
    });
    expect(audit.violations).toEqual([]);

    await act(async () => finishStream?.());
    expect(
      screen.getByRole("link", { name: "Password Reset (doc-1)" }),
    ).toHaveAttribute("href", expect.stringContaining("source-doc-1"));
    expect(screen.getByText(/Use the reset link/)).toBeInTheDocument();

    const completedAudit = await axe.run(container, {
      runOnly: {
        type: "tag",
        values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"],
      },
    });
    expect(completedAudit.violations).toEqual([]);
  });
});
