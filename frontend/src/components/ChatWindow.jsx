import { useEffect, useRef } from 'react';
import Message from './Message';

const PROVIDERS = [
  { id: 'chatgpt', label: 'ChatGPT' },
  { id: 'gemini', label: 'Gemini' },
];

export default function ChatWindow({
  messages,
  activeSessionId,
  input,
  provider,
  onProviderChange,
  onInputChange,
  onSend,
  loading,
}) {
  const bottomRef = useRef(null);
  const showProviderPicker = !activeSessionId && messages.length === 0 && !provider;

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  return (
    <main className="flex-1 h-screen bg-gray-100 flex flex-col">
      <div className="flex-1 overflow-auto p-6">
        {showProviderPicker ? (
          <div className="h-full grid place-items-center">
            <div className="w-full max-w-3xl text-center">
              <div className="mb-3 text-sm font-semibold uppercase tracking-[0.25em] text-gray-500">
                Choose Assistant
              </div>
              <div className="mb-10 text-4xl font-bold text-gray-900">Start a new chat</div>
              <div className="grid gap-5 md:grid-cols-2">
                {PROVIDERS.map((option) => (
                  <button
                    key={option.id}
                    type="button"
                    onClick={() => onProviderChange(option.id)}
                    className="rounded-3xl border border-gray-200 bg-white px-8 py-10 text-left shadow-sm transition hover:-translate-y-1 hover:border-blue-400 hover:shadow-lg"
                  >
                    <div className="mb-3 text-2xl font-semibold text-gray-900">{option.label}</div>
                    <div className="text-sm text-gray-500">
                      {option.id === 'chatgpt'
                        ? 'Use OpenAI for this conversation.'
                        : 'Use Google Gemini for this conversation.'}
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : messages.length === 0 ? (
          <div className="h-full grid place-items-center text-gray-500">
            Start a new conversation with {provider === 'chatgpt' ? 'ChatGPT' : 'Gemini'}.
          </div>
        ) : (
          messages.map((msg) => <Message key={msg.id} role={msg.role} content={msg.content} />)
        )}
        {loading && (
          <div className="text-sm text-gray-500">
            {provider === 'chatgpt' ? 'ChatGPT' : 'Gemini'} is thinking...
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={onSend} className="p-4 border-t bg-white">
        <div className="max-w-4xl mx-auto flex gap-3">
          <textarea
            rows={2}
            value={input}
            onChange={(e) => onInputChange(e.target.value)}
            placeholder={provider ? 'Type your message...' : 'Choose ChatGPT or Gemini to start...'}
            disabled={!provider}
            className="flex-1 resize-none rounded-xl border px-4 py-2 outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="submit"
            disabled={loading || !input.trim() || !provider}
            className="px-5 py-2 rounded-xl bg-blue-600 text-white disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </form>
    </main>
  );
}
