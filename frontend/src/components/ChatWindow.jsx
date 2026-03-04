import { useEffect, useRef } from 'react';
import Message from './Message';

export default function ChatWindow({ messages, input, onInputChange, onSend, loading }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  return (
    <main className="flex-1 h-screen bg-gray-100 flex flex-col">
      <div className="flex-1 overflow-auto p-6">
        {messages.length === 0 ? (
          <div className="h-full grid place-items-center text-gray-500">Start a new conversation.</div>
        ) : (
          messages.map((msg) => <Message key={msg.id} role={msg.role} content={msg.content} />)
        )}
        {loading && <div className="text-sm text-gray-500">Assistant is thinking...</div>}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={onSend} className="p-4 border-t bg-white">
        <div className="max-w-4xl mx-auto flex gap-3">
          <textarea
            rows={2}
            value={input}
            onChange={(e) => onInputChange(e.target.value)}
            placeholder="Type your message..."
            className="flex-1 resize-none rounded-xl border px-4 py-2 outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="px-5 py-2 rounded-xl bg-blue-600 text-white disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </form>
    </main>
  );
}
