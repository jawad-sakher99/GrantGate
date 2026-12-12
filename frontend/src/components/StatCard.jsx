export function StatCard({ label, value, note, children }) {
  return (
    <div className="stat">
      <span className="stat__label">{label}</span>
      <span className="stat__value num">{value}</span>
      {note && <span className="stat__note">{note}</span>}
      {children}
    </div>
  );
}
