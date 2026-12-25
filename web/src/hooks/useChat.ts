import { useState } from "react";

import type { ChatMessage } from "../types/chat";

import { sendChatMessage } from "../services/chatService";

export function useChat() {

  const [messages, setMessages] = useState<ChatMessage[]>([]);

  const [isLoading, setIsLoading] = useState(false);

  const [error, setError] = useState<string | null>(null);

  async function sendMessage(content: string) {

    const trimmedMessage = content.trim();

    if (!trimmedMessage || isLoading) {
      return;
    }

    setError(null);

    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: trimmedMessage,
      status: "sending",
      createdAt: new Date(),
    };

    // Optimistic update
    setMessages((previous) => [
      ...previous,
      userMessage,
    ]);

    setIsLoading(true);

    try {

      const response = await sendChatMessage(trimmedMessage);

      // Mark user message as sent
      setMessages((previous) =>
        previous.map((message) =>
          message.id === userMessage.id
            ? { ...message, status: "sent" }
            : message,
        ),
      );

      const assistantMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: response,
        status: "sent",
        createdAt: new Date(),
      };

      setMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);

    } catch {

      // Rollback optimistic message
      setMessages((previous) =>
        previous.filter(
          (message) => message.id !== userMessage.id,
        ),
      );

      setError("Unable to send message. Please try again.");

    } finally {

      setIsLoading(false);

    }
  }

  return {
    messages,
    isLoading,
    error,
    sendMessage,
  };
}