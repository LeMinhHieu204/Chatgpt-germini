export default function Sidebar({ sessions, activeSessionId, onNewChat, onSelectSession }) {
  return (
    <aside className="w-72 bg-gray-950 text-gray-100 h-screen p-4 flex flex-col">
      <button
        onClick={onNewChat}
        className="w-full py-2 px-4 rounded-lg bg-blue-600 hover:bg-blue-500 transition font-medium"
      >
        + New Chat
      </button>

      <div className="mt-4 text-xs uppercase text-gray-400 tracking-wider">History</div>
      <div className="mt-2 space-y-2 overflow-auto">
        {sessions.map((session) => (
          <button
            key={session.id}
            onClick={() => onSelectSession(session.id)}
            className={`w-full text-left px-3 py-2 rounded-lg text-sm transition ${
              activeSessionId === session.id ? 'bg-gray-800' : 'hover:bg-gray-900'
            }`}
          >
            {new Date(session.created_at).toLocaleString()}
          </button>
        ))}
      </div>
    </aside>
  );
}
