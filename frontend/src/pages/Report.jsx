import { useLoad } from "../useLoad.js";

export default function Report({ callId }) {
  const [report, error] = useLoad(`calls/${callId}/report`);

  if (error) return <p role="alert">{error}</p>;
  if (!report) return null;
  return (
    <>
      <p>
        {Object.entries(report.counts)
          .filter(([, n]) => n > 0)
          .map(([state, n]) => `${state.replace("_", " ")}: ${n}`)
          .join(" · ") || "No proposals"}
      </p>
      <p>
        Requested {report.requested_total} · awarded {report.awarded_total}
      </p>
      {report.overdue.length > 0 && (
        <div role="alert">
          Overdue reviews:
          <ul>
            {report.overdue.map((o) => (
              <li key={`${o.proposal}-${o.reviewer}`}>
                {o.proposal}: {o.reviewer}, due {o.due_date}
              </li>
            ))}
          </ul>
        </div>
      )}
      {report.unassignable.length > 0 && (
        <div role="alert">No eligible reviewer left for: {report.unassignable.join(", ")}</div>
      )}
    </>
  );
}
