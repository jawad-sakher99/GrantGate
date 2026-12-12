import { Gavel } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router";

import { api } from "../api.js";
import {
  Badge,
  Banner,
  Button,
  Card,
  ConfirmDialog,
  EmptyState,
  PageHeader,
  ProgressBar,
  Skeleton,
  StateBadge,
  Table,
  useToast,
} from "../components";
import { money } from "../format.js";
import { useLoad } from "../useLoad.js";

// Screen 5. The totals here are only a guide; the server checks the fund.
function Form({ data, onDecided }) {
  const [amounts, setAmounts] = useState(() =>
    Object.fromEntries(data.proposals.map((p) => [p.id, p.suggested])),
  );
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");
  const toast = useToast();
  const fund = Number(data.total_fund);
  const total = Object.values(amounts).reduce((sum, value) => sum + Number(value || 0), 0);
  const over = total > fund;
  const awarded = Object.values(amounts).filter((v) => Number(v) > 0).length;

  async function confirm() {
    try {
      const awards = Object.fromEntries(
        Object.entries(amounts).map(([id, value]) => [id, value || "0"]),
      );
      await api(`calls/${data.call}/decision`, { awards });
      toast("The call is decided. Every PI has been notified.");
      onDecided();
    } catch (failure) {
      setError(failure.message);
      setConfirming(false);
    }
  }

  return (
    <>
      {error && (
        <Banner tone="danger" title="The decision was not saved">
          <span>{error}</span>
        </Banner>
      )}
      <Card flush>
        <Table caption="Reviewed proposals, highest average first">
          <thead>
            <tr>
              <th scope="col">Rank</th>
              <th scope="col">Proposal</th>
              <th scope="col">PI</th>
              <th scope="col" className="right">
                Average
              </th>
              <th scope="col" className="right">
                Requested
              </th>
              <th scope="col">Award in JOD (0 declines)</th>
            </tr>
          </thead>
          <tbody>
            {data.proposals.map((p, index) => {
              const tooMuch = Number(amounts[p.id]) > Number(p.requested_budget);
              return (
                <tr key={p.id} className={p.eligible ? undefined : "row--excluded"}>
                  <td className="num">{index + 1}</td>
                  <td>{p.title}</td>
                  <td>{p.pi}</td>
                  <td className="right">{p.average}</td>
                  <td className="right">{money(p.requested_budget)}</td>
                  <td>
                    {p.eligible ? (
                      <div className="stack stack--tight">
                        <input
                          className="input amount-input"
                          type="number"
                          step="0.01"
                          min="0"
                          aria-label={`Award for ${p.title}`}
                          aria-invalid={tooMuch ? "true" : undefined}
                          value={amounts[p.id]}
                          onChange={(e) => setAmounts({ ...amounts, [p.id]: e.target.value })}
                        />
                        {tooMuch && (
                          <span className="field__error">
                            More than the {money(p.requested_budget)} requested.
                          </span>
                        )}
                      </div>
                    ) : (
                      <Badge>Below {data.min_average}</Badge>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </Table>
      </Card>
      <div className={`summary-bar${over ? " summary-bar--over" : ""}`} role="status">
        <div className="summary-bar__figures stack stack--tight">
          <span className="summary-bar__total num">
            {money(total)} <span className="muted small">of a fund of {money(fund)}</span>
          </span>
          <ProgressBar value={total} max={fund} over={over} label="Awards compared with the fund" />
          <span className={over ? "field__error" : "muted small"}>
            {over
              ? `Over the fund by ${money(total - fund)}. Lower an award before you decide.`
              : `${money(fund - total)} left in the fund.`}
          </span>
        </div>
        <Button variant="primary" icon={Gavel} onClick={() => setConfirming(true)}>
          Decide the call
        </Button>
      </div>
      <ConfirmDialog
        open={confirming}
        title="Decide this call?"
        confirmLabel="Confirm decision"
        onConfirm={confirm}
        onCancel={() => setConfirming(false)}
      >
        <p>A call can be decided only once. Every PI will be notified.</p>
        <p className="muted">
          {awarded} {awarded === 1 ? "proposal is" : "proposals are"} awarded, {money(total)} of{" "}
          {money(fund)}.
        </p>
      </ConfirmDialog>
    </>
  );
}

export default function Decision() {
  const { callId } = useParams();
  const [data, error, reload] = useLoad(`calls/${callId}/decision`);
  const crumbs = [
    { label: "Calls", to: "/" },
    { label: data?.title ?? "Call", to: `/calls/${callId}` },
    { label: "Decision" },
  ];

  if (error) return <Banner tone="danger">{error}</Banner>;
  if (!data) return <Skeleton lines={6} />;

  return (
    <>
      <PageHeader title={`Decision: ${data.title}`} crumbs={crumbs} />
      {data.decided ? (
        <>
          <Banner tone="success" title="This call has been decided" />
          <Card flush>
            <Table caption="Outcome of each proposal">
              <thead>
                <tr>
                  <th scope="col">Proposal</th>
                  <th scope="col" className="right">
                    Average
                  </th>
                  <th scope="col">Outcome</th>
                  <th scope="col" className="right">
                    Awarded
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.decided_proposals.map((p) => (
                  <tr key={p.id}>
                    <td>{p.title}</td>
                    <td className="right">{p.average}</td>
                    <td>
                      <StateBadge state={p.state} />
                    </td>
                    <td className="right">{money(p.awarded_amount)}</td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </Card>
        </>
      ) : data.before_deadline ? (
        <Card>
          <EmptyState title="Not ready yet">The call can be decided after its deadline.</EmptyState>
        </Card>
      ) : data.still_under_review.length > 0 ? (
        <Card title="These proposals are still under review:">
          <ul className="list">
            {data.still_under_review.map((title) => (
              <li className="list-item" key={title}>
                {title}
              </li>
            ))}
          </ul>
        </Card>
      ) : (
        <Form data={data} onDecided={reload} />
      )}
    </>
  );
}
