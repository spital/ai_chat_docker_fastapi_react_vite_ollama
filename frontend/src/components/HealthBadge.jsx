export default function HealthBadge({ healthy }) {
  return (
    <div className={`health-badge ${healthy ? 'ok' : 'bad'}`}>
      <span className="dot" />
      <span>{healthy ? 'API Healthy' : 'API Unreachable'}</span>
    </div>
  );
}
