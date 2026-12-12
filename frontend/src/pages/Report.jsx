import { Banner, Skeleton, StatCard, StateBadge } from "../components";
import { money, plainDate } from "../format.js";
import { useLoad } from "../useLoad.js";

const MAX_SHOWN = 5;

// Overdue reviews and proposals nobody can review, as banners. `callTitle` names the call on the dashboard.
export function ReportAlerts({ report, callTitle }) {
  const where = callTitle ? `${callTitle}: ` : "";
  return (
    <>
      {report.overdue.length > 0 && (
        <Banner
          tone="warn"
          title={`${where}${report.overdue.length} overdue ${report.overdue.length === 1 ? "review" : "reviews"}`}
        >
          <ul className="list">
            {report.overdue.slice(0, MAX_SHOWN).map((o) => (
              <li key={`${o.proposal}-${o.reviewer}`}>
                {o.proposal}: {o.reviewer}, due {plainDate(o.due_date)}
              </li>
            ))}
          </ul>
          {report.overdue.length > MAX_SHOWN && (
            <span className="small">and {report.overdue.length - MAX_SHOWN} more</span>
          )}
        </Banner>
      )}
      {report.unassignable.length > 0 && (
        <Banner tone="danger" title={`${where}no eligible reviewer left`}>
          <span>{report.unassignable.join(", ")}</span>
        </Banner>
      )}
    </>
  );
}

export function StateCounts({ counts }) {
  const shown = Object.entries(counts).filter(([, n]) => n > 0);
  if (shown.length === 0) return <span className="stat__note">No proposals yet</span>;
  return (
    <div className="stat__badges">
      {shown.map(([state, n]) => (
        <span className="row" key={state}>
          <StateBadge state={state} />
          <span className="small num">{n}</span>
        </span>
      ))}
    </div>
  );
}

export default function Report({ callId }) {
  const [report, error] = useLoad(`calls/${callId}/report`);

  if (error) return <Banner tone="danger">{error}</Banner>;
  if (!report) return <Skeleton lines={2} />;
  const total = Object.values(report.counts).reduce((a, b) => a + b, 0);
  return (
    <>
      <div className="stats">
        <StatCard label="Proposals" value={total}>
          <StateCounts counts={report.counts} />
        </StatCard>
        <StatCard label="Requested" value={money(report.requested_total)} />
        <StatCard label="Awarded" value={money(report.awarded_total)} />
      </div>
      <ReportAlerts report={report} />
    </>
  );
}
