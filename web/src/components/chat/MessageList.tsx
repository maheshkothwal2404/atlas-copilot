import type { ChatMessage } from "../../types/chat";

import MessageBubble from "./MessageBubble";

type MessageListProps = {
  messages: ChatMessage[];
  isLoading: boolean;
};

export default function MessageList({
  messages,
  isLoading,
}: MessageListProps) {

  return (
    <div
      role="log"
      aria-label="Conversation"
      aria-live="polite"
      aria-relevant="additions text"
      className="flex-1 overflow-y-auto p-5"
    >
      {messages.length === 0 && (
        <div className="text-center text-slate-500 mt-20">
          <h2 className="text-xl font-semibold">
            Welcome to Atlas Copilot
          </h2>

          <p className="mt-2">
            How can I help you today?
          </p>
        </div>
      )}

      {messages.map((message) => (
        <MessageBubble
          key={message.id}
          message={message}
        />
      ))}

      {isLoading && (
        <p className="text-sm text-slate-500">
          Atlas Copilot is preparing your answer...
        </p>
      )}
    </div>
  );
}