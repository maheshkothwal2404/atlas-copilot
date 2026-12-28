import { useChat } from "../../hooks/useChat";

import MessageList from "./MessageList";

import ChatInput from "./ChatInput";

export default function ChatPanel() {
  const {
    messages,
    isLoading,
    error,
    statusMessage,
    sendMessage,
    stopGeneration,
    retryLastMessage,
    canRetry,
    documents,
    isLoadingDocuments,
    documentsError,
    isIngesting,
    ingestDocuments,
  } = useChat();

  return (
    <div className="flex flex-col h-[80vh] bg-slate-50 border rounded-xl shadow">
      <div className="bg-primary text-white p-4 rounded-t-xl">
        <h2 className="text-lg font-semibold">
          Atlas Copilot Assistant
        </h2>

        <p className="text-sm opacity-80">
          Your AI support assistant
        </p>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 border-b bg-white px-4 py-3">
        <div>
          <p role="status" aria-live="polite" className="text-sm text-slate-700">
            {statusMessage}
          </p>
          {isLoadingDocuments ? (
            <p className="text-xs text-slate-500">Checking available documents...</p>
          ) : documentsError ? (
            <p role="alert" className="text-xs text-red-700">
              Documents unavailable: {documentsError.message}
            </p>
          ) : (
            <p className="text-xs text-slate-500">
              {documents?.total_records ?? 0} source records available
            </p>
          )}
        </div>
        <button
          type="button"
          onClick={ingestDocuments}
          disabled={isIngesting || isLoading}
          className="rounded border px-3 py-2 text-sm disabled:opacity-50"
        >
          {isIngesting
            ? "Ingesting..."
            : documents?.total_records
              ? "Re-ingest documents"
              : "Ingest documents"}
        </button>
      </div>

      <MessageList
        messages={messages}
        isLoading={isLoading}
      />

      {error && (
        <div role="alert" className="bg-red-100 text-red-700 p-3 mx-4 mb-2 rounded">
          <strong className="mr-1 capitalize">{error.kind} error:</strong>
          {error.status ? ` ${error.status} —` : ""} {error.message}
        </div>
      )}

      {(isLoading || canRetry) && (
        <div className="flex justify-end gap-2 px-4 pb-2">
          {isLoading ? (
            <button
              type="button"
              onClick={stopGeneration}
              className="rounded border border-red-300 px-3 py-2 text-sm text-red-700"
            >
              Stop
            </button>
          ) : (
            <button
              type="button"
              onClick={retryLastMessage}
              className="rounded border px-3 py-2 text-sm"
            >
              Retry
            </button>
          )}
        </div>
      )}

      <ChatInput
        onSend={sendMessage}
        isLoading={isLoading}
      />
    </div>
  );
}