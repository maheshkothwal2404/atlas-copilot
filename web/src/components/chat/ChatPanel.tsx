import { useChat } from "../../hooks/useChat";

import MessageList from "./MessageList";

import ChatInput from "./ChatInput";

export default function ChatPanel() {

  const {
    messages,
    isLoading,
    error,
    sendMessage,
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

      <MessageList
        messages={messages}
        isLoading={isLoading}
      />

      {error && (
        <div className="bg-red-100 text-red-700 p-3 mx-4 mb-2 rounded">
          {error}
        </div>
      )}

      <ChatInput
        onSend={sendMessage}
        isLoading={isLoading}
      />

    </div>
  );
}