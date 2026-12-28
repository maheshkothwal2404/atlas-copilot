import type { ChatMessage } from "../../types/chat";

type MessageBubbleProps = {
  message: ChatMessage;
};

export default function MessageBubble({
  message,
}: MessageBubbleProps) {
  const isUser = message.role === "user";
  const statusLabel = {
    sending: "Sending...",
    streaming: "Generating...",
    sent: "",
    stopped: "Stopped — partial answer",
    failed: "Incomplete answer",
  }[message.status];

  return (
    <div
      className={`flex mb-4 ${
        isUser ? "justify-end" : "justify-start"
      }`}
    >
      <div
        className={`max-w-[75%] rounded-xl px-4 py-3 ${
          isUser
            ? "bg-primary text-white"
            : "bg-white text-slate-800 shadow"
        }`}
      >
        <p className="whitespace-pre-wrap">
          {message.content || (message.status === "streaming" ? "..." : "")}
        </p>

        {statusLabel && (
          <small className="block mt-2 opacity-70">
            {statusLabel}
          </small>
        )}

        {message.citations && message.citations.length > 0 && (
          <p className="mt-2 text-xs opacity-75">
            Sources: {message.citations.join(", ")}
          </p>
        )}
      </div>
    </div>
  );
}