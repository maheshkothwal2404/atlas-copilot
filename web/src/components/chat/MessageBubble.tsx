import type { ChatMessage } from "../../types/chat";

type MessageBubbleProps = {
  message: ChatMessage;
};

export default function MessageBubble({
  message,
}: MessageBubbleProps) {
  const isUser = message.role === "user";
  const sourcesById = new Map(
    (message.sources ?? []).map((source) => [source.record_id, source]),
  );
  const contentParts = message.content.split(/(\[[^\]]+\])/g);
  const sourceElementId = (recordId: string) =>
    `${message.id}-source-${encodeURIComponent(recordId)}`;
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
          {message.content
            ? contentParts.map((part, index) => {
                const citation = /^\[([^\]]+)\]$/.exec(part);
                const source = citation ? sourcesById.get(citation[1]) : undefined;
                return source ? (
                  <a
                    key={`${source.record_id}-${index}`}
                    href={`#${sourceElementId(source.record_id)}`}
                    className="text-primary underline"
                  >
                    {part}
                  </a>
                ) : (
                  <span key={`text-${index}`}>{part}</span>
                );
              })
            : message.status === "streaming"
              ? "..."
              : ""}
        </p>

        {statusLabel && (
          <small className="block mt-2 opacity-70">
            {statusLabel}
          </small>
        )}

        {message.sources && message.sources.length > 0 && (
          <section aria-label="Sources" className="mt-3 border-t pt-2 text-xs">
            <h3 className="font-semibold">Sources</h3>
            {message.sources.map((source) => (
              <div
                key={source.record_id}
                id={sourceElementId(source.record_id)}
                className="mt-2 scroll-mt-4"
              >
                <a
                  href={`#${sourceElementId(source.record_id)}`}
                  className="font-medium text-primary underline"
                >
                  {source.title} ({source.record_id})
                </a>
                <p className="text-slate-600">
                  {source.source} · {source.excerpt}
                </p>
              </div>
            ))}
          </section>
        )}
      </div>
    </div>
  );
}