const API_BASE = '/api';

async function request(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  });

  const data = await res.json();
  if (!res.ok) {
    throw new Error(data?.detail?.error || data?.detail || `HTTP ${res.status}`);
  }
  return data;
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error(`Health failed: ${res.status}`);
  return res.json();
}

export async function sendChat(prompt, maxTokens = 512) {
  return request('/chat', { prompt, max_tokens: maxTokens, temperature: 0.2 });
}

export async function sendAskDocs(question, maxTokens = 512) {
  return request('/ask-docs', { question, max_tokens: maxTokens, temperature: 0.2 });
}

export async function sendNetSearch(query, count = 5) {
  return request('/net-search', { query, count });
}
