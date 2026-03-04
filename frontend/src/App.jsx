import { useEffect, useState } from 'react';
import { fetchMessages, fetchSessions, sendChatMessage } from './api';
import Sidebar from './components/Sidebar';
import ChatWindow from './components/ChatWindow';

export default function App() {
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [provider, setProvider] = useState(null);
  const [loading, setLoading] = useState(false);

  const loadSessions = async () => {
    try {
      const data = await fetchSessions();
      setSessions(data);
    } catch {
      setSessions([]);
    }
  };

  const loadMessages = async (sessionId) => {
    if (!sessionId) return;
    const data = await fetchMessages(sessionId);
    setMessages(data);
  };

  useEffect(() => {
    loadSessions();
  }, []);

  useEffect(() => {
    loadMessages(activeSessionId);
  }, [activeSessionId]);

  const handleNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
    setInput('');
    setProvider(null);
  };

  const handleSend = async (e) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading || !provider) return;

    setLoading(true);
    setInput('');

    try {
      const data = await sendChatMessage({
        session_id: activeSessionId,
        provider,
        message: text,
      });
      const newSessionId = data.session_id;
      if (!activeSessionId) setActiveSessionId(newSessionId);

      setMessages((prev) => [...prev, data.user_message, data.assistant_message]);
      await loadSessions();
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          id: `error-${Date.now()}`,
          role: 'assistant',
          content: error?.response?.data?.detail || 'Error connecting to backend.',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-gray-100">
      <Sidebar
        sessions={sessions}
        activeSessionId={activeSessionId}
        onNewChat={handleNewChat}
        onSelectSession={setActiveSessionId}
      />
      <ChatWindow
        messages={messages}
        activeSessionId={activeSessionId}
        input={input}
        provider={provider}
        onProviderChange={setProvider}
        onInputChange={setInput}
        onSend={handleSend}
        loading={loading}
      />
    </div>
  );
}
