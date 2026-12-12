export function ProgressBar({ value, max, label, over }) {
  const percent = max > 0 ? Math.min(100, (value / max) * 100) : 0;
  const state = over ? " progress--over" : value >= max && max > 0 ? " progress--full" : "";
  return (
    <div
      className={`progress${state}`}
      role="progressbar"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={max}
      aria-valuenow={Math.min(value, max)}
    >
      <div className="progress__bar" style={{ width: `${percent}%` }} />
    </div>
  );
}
