import { Plus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import { api } from "../api.js";
import {
  Badge,
  Banner,
  Button,
  ButtonLink,
  Card,
  Dialog,
  EmptyState,
  FormField,
  PageHeader,
  Skeleton,
  StatCard,
  Table,
  useToast,
} from "../components";
import { friendlyDate, money, plainDate } from "../format.js";
import { useEach, useLoad } from "../useLoad.js";
import { ReportAlerts, StateCounts } from "./Report.jsx";

function OpenCallForm({ onOpened, onClose }) {
  const [error, setError] = useState("");
  const toast = useToast();

  async function submit(event) {
    event.preventDefault();
    try {
      await api("calls", Object.fromEntries(new FormData(event.currentTarget)));
      toast("Call opened.");
      onOpened();
    } catch (failure) {
      setError(failure.message);
    }
  }

  return (
    <form className="form" onSubmit={submit}>
      {error && <Banner tone="danger">{error}</Banner>}
      <FormField label="Title">
        <input className="input" name="title" required maxLength={200} />
      </FormField>
      <FormField label="Description">
        <textarea className="textarea" name="description" maxLength={5000} />
      </FormField>
      <FormField label="Deadline" hint="Proposals can be submitted until this date.">
        <input className="input" name="deadline" type="date" required />
      </FormField>
      <FormField label="Budget cap per proposal" hint="In JOD.">
        <input className="input" name="budget_cap" type="number" step="0.01" required />
      </FormField>
      <FormField label="Total fund" hint="In JOD. Awards can never add up to more than this.">
        <input className="input" name="total_fund" type="number" step="0.01" required />
      </FormField>
      <div className="form__actions">
        <Button variant="primary" type="submit">
          Open call
        </Button>
        <Button onClick={onClose}>Cancel</Button>
      </div>
    </form>
  );
}

const sum = (list) => list.reduce((a, b) => a + b, 0);

function ActionChips({ report, ready }) {
  if (!report) return null;
  const chips = [];
  if (ready)
    chips.push(
      <Badge key="ready" tone="success">
        Ready to decide
      </Badge>,
    );
  if (report.counts.submitted > 0)
    chips.push(
      <Badge key="screen" tone="info">
        {report.counts.submitted} to screen
      </Badge>,
    );
  if (report.overdue.length > 0)
    chips.push(
      <Badge key="overdue" tone="warn">
        {report.overdue.length} overdue
      </Badge>,
    );
  if (report.unassignable.length > 0)
    chips.push(
      <Badge key="stuck" tone="danger">
        {report.unassignable.length} without an eligible reviewer
      </Badge>,
    );
  return chips.length > 0 ? (
    <div className="row">{chips}</div>
  ) : (
    <span className="muted">Nothing to do</span>
  );
}

export default function Calls({ me }) {
  const [calls, error, reload] = useLoad("calls");
  const [panel, setPanel] = useState(false);
  const staff = me.role === "officer" || me.role === "dean";
  const reports = useEach(staff ? calls : undefined, "report");
  const previews = useEach(me.role === "dean" ? calls : undefined, "decision");
  const loaded = calls && (!staff || Object.keys(reports).length === calls.length);
  const list = calls ? calls.map((call) => reports[call.id]).filter(Boolean) : [];
  const ready = (call) => {
    const p = previews[call.id];
    return Boolean(p && !p.decided && !p.before_deadline && p.still_under_review.length === 0);
  };

  const totals = {
    requested: sum(list.map((r) => Number(r.requested_total))),
    awarded: sum(list.map((r) => Number(r.awarded_total))),
  };
  const byState = {};
  for (const r of list)
    for (const [s, n] of Object.entries(r.counts)) byState[s] = (byState[s] ?? 0) + n;
  const openAction = (
    <Button variant="accent" icon={Plus} onClick={() => setPanel(true)}>
      Open a call
    </Button>
  );

  return (
    <>
      <PageHeader
        title="Calls"
        subtitle="Every call, and what needs your attention."
        actions={me.role === "officer" && openAction}
      />
      {error && <Banner tone="danger">{error}</Banner>}
      {!calls && !error && <Skeleton lines={6} />}
      {staff && loaded && calls.length > 0 && (
        <>
          <div className="stats">
            <StatCard
              label="Open calls"
              value={calls.filter((c) => c.is_open).length}
              note={`of ${calls.length} ${calls.length === 1 ? "call" : "calls"}`}
            />
            <StatCard label="Proposals" value={sum(Object.values(byState))}>
              <StateCounts counts={byState} />
            </StatCard>
            <StatCard label="Requested" value={money(totals.requested)} note="across all calls" />
            <StatCard
              label="Awarded"
              value={money(totals.awarded)}
              note={
                totals.requested > 0
                  ? `${Math.round((totals.awarded / totals.requested) * 100)}% of requested`
                  : "Nothing awarded yet"
              }
            />
          </div>
          {calls.map((call) => (
            <ReportAlerts
              key={call.id}
              report={reports[call.id] ?? { overdue: [], unassignable: [] }}
              callTitle={call.title}
            />
          ))}
        </>
      )}
      {calls?.length === 0 && (
        <Card>
          <EmptyState title="No calls yet" action={me.role === "officer" ? openAction : undefined}>
            {me.role === "officer"
              ? "Open the first call to start receiving proposals."
              : "A call will appear here as soon as the Deanship opens one."}
          </EmptyState>
        </Card>
      )}
      {calls?.length > 0 && (
        <Card flush title="All calls">
          <Table caption="All calls" hideCaption>
            <thead>
              <tr>
                <th scope="col">Title</th>
                <th scope="col">Deadline</th>
                <th scope="col" className="right">
                  Cap
                </th>
                <th scope="col" className="right">
                  Fund
                </th>
                <th scope="col">Status</th>
                {staff && <th scope="col">Needs action</th>}
              </tr>
            </thead>
            <tbody>
              {calls.map((call) => (
                <tr key={call.id}>
                  <td>{staff ? <Link to={`/calls/${call.id}`}>{call.title}</Link> : call.title}</td>
                  <td>{call.is_open ? friendlyDate(call.deadline) : plainDate(call.deadline)}</td>
                  <td className="right">{money(call.budget_cap)}</td>
                  <td className="right">{money(call.total_fund)}</td>
                  <td>
                    {call.decided ? (
                      <Badge tone="navy">Decided</Badge>
                    ) : call.is_open ? (
                      <Badge tone="success">Open</Badge>
                    ) : (
                      <Badge>Closed</Badge>
                    )}
                  </td>
                  {staff && (
                    <td>
                      <div className="row">
                        <ActionChips report={reports[call.id]} ready={ready(call)} />
                        {ready(call) && (
                          <ButtonLink
                            size="small"
                            variant="primary"
                            to={`/calls/${call.id}/decision`}
                          >
                            Decide
                          </ButtonLink>
                        )}
                      </div>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </Table>
        </Card>
      )}
      <Dialog open={panel} side title="Open a call" onClose={() => setPanel(false)}>
        <OpenCallForm
          onClose={() => setPanel(false)}
          onOpened={() => {
            setPanel(false);
            reload();
          }}
        />
      </Dialog>
    </>
  );
}
