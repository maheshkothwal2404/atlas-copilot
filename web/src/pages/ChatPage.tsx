import ChatPanel from "../components/chat/ChatPanel";

export default function ChatPage() {
  return (
    <section aria-labelledby="chat-page-title">
      <h1 id="chat-page-title" className="sr-only">
        AI Assistant
      </h1>
      <ChatPanel />
    </section>
  );
}
