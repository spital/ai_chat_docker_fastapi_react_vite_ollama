const MODE_PROMPTS = {
  chat: [
    'Summarize this service in two sentences.',
    'What architecture is used and why?',
    'How should I present this demo in 3 minutes?'
  ],
  docs: [
    'What is the interview objective?',
    'What does this system optimize for?',
    'What should be my fallback plan if demo fails?'
  ],
  net: [
    'Latest Brave Search API docs',
    'FastAPI production deployment checklist',
    'RAG evaluation best practices'
  ]
};

export default function PromptChips({ mode, onPick }) {
  const prompts = MODE_PROMPTS[mode] || MODE_PROMPTS.chat;

  return (
    <div className="chips">
      {prompts.map((p) => (
        <button key={p} className="chip" onClick={() => onPick(p)} type="button">
          {p}
        </button>
      ))}
    </div>
  );
}
