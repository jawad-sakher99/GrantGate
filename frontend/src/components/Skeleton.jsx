export function Skeleton({ lines = 4 }) {
  return (
    <div className="skeleton" role="status" aria-label="Loading">
      {Array.from({ length: lines }, (_, i) => (
        <div className="skeleton__line" key={i} />
      ))}
    </div>
  );
}
