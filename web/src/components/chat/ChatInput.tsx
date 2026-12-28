import { useState, type FormEvent } from "react";

type ChatInputProps = {
  onSend: (message: string) => void;
  isLoading: boolean;
};

export default function ChatInput({
  onSend,
  isLoading,
}: ChatInputProps) {
  const [input, setInput] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const message = input.trim();

    if (!message || isLoading) {
      return;
    }

    void onSend(message);

    setInput("");
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="flex gap-3 border-t p-4 bg-white"
    >
      <label htmlFor="chat-question" className="sr-only">
        Ask Atlas Copilot a question
      </label>
      <input
        id="chat-question"
        type="text"
        value={input}
        onChange={(event) => setInput(event.target.value)}
        placeholder="Ask Atlas Copilot..."
        className="flex-1 border rounded-lg px-4 py-3 outline-none focus:ring-2 focus:ring-primary"
        disabled={isLoading}
      />

      <button
        type="submit"
        disabled={!input.trim() || isLoading}
        className="bg-primary text-white px-6 py-3 rounded-lg disabled:opacity-50"
      >
        Send
      </button>
    </form>
  );
}