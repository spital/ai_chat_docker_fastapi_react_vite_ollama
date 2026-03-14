import { useEffect, useMemo, useState } from 'react';
import { fetchHealth, sendAskDocs, sendChat, sendNetSearch } from './api.js';
import BackgroundFX from './components/BackgroundFX.jsx';
import HealthBadge from './components/HealthBadge.jsx';
import MessageList from './components/MessageList.jsx';
import PromptChips from './components/PromptChips.jsx';

function uid() {
  return Math.random().toString(36).slice(2);
}

export default function App() {
  const [mode, setMode] = useState('chat');
  const [healthy, setHealthy] = useState(false);
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [messages, setMessages] = useState([
    {
      id: uid(),
      role: 'assistant',
      text: 'Welcome. This UI is connected to your live AI backend over HTTPS.',
      model: 'system',
      latencyMs: 0,
    },
  ]);

  useEffect(() => {
    let cancelled = false;
    const ping = async () => {
      try {
        await fetchHealth();
        if (!cancelled) {
          setHealthy(true);
          setError('');
        }
      } catch {
        if (!cancelled) setHealthy(false);
      }
    };

    ping();
    const t = setInterval(ping, 8000);
    return () => {
      cancelled = true;
      clearInterval(t);
    };
  }, []);

  useEffect(() => {
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduceMotion) return undefined;

    const onMove = (event) => {
      const x = Math.round((event.clientX / window.innerWidth) * 100);
      const y = Math.round((event.clientY / window.innerHeight) * 100);
      document.documentElement.style.setProperty('--mx', `${x}%`);
      document.documentElement.style.setProperty('--my', `${y}%`);
    };

    window.addEventListener('pointermove', onMove);
    return () => window.removeEventListener('pointermove', onMove);
  }, []);

  const placeholder = useMemo(() => {
    if (mode === 'chat') return 'Ask anything about architecture, deployment, or the demo.';
    if (mode === 'docs') return 'Ask with context from local interview docs.';
    return 'Search the internet and return concise links and summaries.';
  }, [mode]);

  const submit = async () => {
    const trimmed = prompt.trim();
    if (!trimmed || loading) return;

    setError('');
    setLoading(true);

    const userMsg = { id: uid(), role: 'user', text: trimmed };
    setMessages((prev) => [...prev, userMsg]);
    setPrompt('');

    try {
      let res;
      if (mode === 'chat') {
        res = await sendChat(trimmed, 420);
      } else if (mode === 'docs') {
        res = await sendAskDocs(trimmed, 420);
      } else {
        res = await sendNetSearch(trimmed, 5);
      }

      setMessages((prev) => [
        ...prev,
        {
          id: uid(),
          role: 'assistant',
          text: res.answer,
          model: mode === 'net' ? res.provider || 'brave-web-search' : res.model,
          latencyMs: res.latency_ms,
        },
      ]);
    } catch (e) {
      setError(e.message || 'Request failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page">
      <BackgroundFX />
      <div className="spotlight" />
      <main className="shell">
        <header className="topbar">
          <div>
            <p className="eyebrow">GENAI SYSTEM DEMO</p>
            <h1>BigHub AI Interface</h1>
          </div>
          <HealthBadge healthy={healthy} />
        </header>

        <section className="controls">
          <div className="mode-switch" role="tablist" aria-label="Mode">
            <button
              className={mode === 'chat' ? 'active' : ''}
              onClick={() => setMode('chat')}
              type="button"
            >
              Chat Mode
            </button>
            <button
              className={mode === 'docs' ? 'active' : ''}
              onClick={() => setMode('docs')}
              type="button"
            >
              Ask Docs
            </button>
            <button
              className={mode === 'net' ? 'active' : ''}
              onClick={() => setMode('net')}
              type="button"
            >
              Net Search
            </button>
          </div>
          <PromptChips mode={mode} onPick={setPrompt} />
        </section>

        {error && <div className="error-banner">{error}</div>}

        <MessageList messages={messages} loading={loading} />

        <section className="composer">
          <textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder={placeholder}
            rows={3}
            maxLength={8000}
          />
          <button onClick={submit} disabled={loading || !prompt.trim()} type="button">
            {loading ? 'Working...' : mode === 'chat' ? 'Send Chat' : mode === 'docs' ? 'Ask with Docs' : 'Search Web'}
          </button>
        </section>
      </main>
    </div>
  );
}
