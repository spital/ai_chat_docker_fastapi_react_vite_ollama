import { useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';

export default function MessageList({ messages, loading }) {
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  return (
    <div className="messages-panel">
      {messages.map((msg) => (
        <article key={msg.id} className={`msg ${msg.role}`}>
          <header>
            <span className="role">{msg.role === 'user' ? 'You' : 'Assistant'}</span>
            {msg.latencyMs !== undefined && (
              <span className="meta">{msg.model} | {msg.latencyMs} ms</span>
            )}
          </header>

          {msg.role === 'assistant' ? (
            <div className="md-body">
              <ReactMarkdown>{msg.text}</ReactMarkdown>
            </div>
          ) : (
            <p>{msg.text}</p>
          )}
        </article>
      ))}
      {loading && <div className="loading">Generating response...</div>}
      <div ref={endRef} />
    </div>
  );
}
