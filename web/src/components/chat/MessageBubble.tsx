import type { ChatMessage } from "../../types/chat";

type MessageBubbleProps = {
  message: ChatMessage;
};

export default function MessageBubble({
  message,
}: MessageBubbleProps) {

  const isUser = message.role === "user";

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
        <p>{message.content}</p>

        {message.status === "sending" && (
          <small className="block mt-2 opacity-70">
            Sending...
          </small>
        )}
      </div>
    </div>
  );
}