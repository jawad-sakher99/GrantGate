import { useState } from "react";
import { useParams } from "react-router";

import { api } from "../api.js";
import { useLoad } from "../useLoad.js";

// Screen 5. The totals here are only a guide; the server checks the fund.
function Form({ data, onDecided }) {
  const [amounts, setAmounts] = useState(() =>
    Object.fromEntries(data.proposals.map((p) => [p.id, p.suggested])),
  );
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");
  const total = Object.values(amounts).reduce((sum, value) => sum + Number(value || 0), 0);

  async function confirm() {
    try {
      const awards = Object.fromEntries(
        Object.entries(amounts).map(([id, value]) => [id, value || "0"]),
      );
      await api(`calls/${data.call}/decision`, { awards });
      onDecided();
    } catch (failure) {
      setError(failure.message);
      setConfirming(false);
    }
  }

  return (
    <>
      <p role="status">
        Running total {total.toFixed(2)} of a fund of {data.total_fund}
        {total > Number(data.total_fund) && " (over the fund)"}
      </p>
      <table>
        <caption>Reviewed proposals, highest average first</caption>
        <thead>
          <tr>
            <th scope="col">Proposal</th>
            <th scope="col">PI</th>
            <th scope="col">Average</th>
            <th scope="col">Requested</th>
            <th scope="col">Award (0 declines)</th>
          </tr>
        </thead>
        <tbody>
          {data.proposals.map((p) => (
            <tr key={p.id} className={p.eligible ? undefined : "excluded"}>
              <td>{p.title}</td>
              <td>{p.pi}</td>
              <td>{p.average}</td>
              <td>{p.requested_budget}</td>
              <td>
                {p.eligible ? (
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    aria-label={`Award for ${p.title}`}
                    value={amounts[p.id]}
                    onChange={(e) => setAmounts({ ...amounts, [p.id]: e.target.value })}
                  />
                ) : (
                  `Below ${data.min_average}`
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {error && <p role="alert">{error}</p>}
      {confirming ? (
        <p>
          A call can be decided only once. Every PI will be notified.{" "}
          <button type="button" onClick={confirm}>
            Confirm decision
          </button>{" "}
          <button type="button" onClick={() => setConfirming(false)}>
            Cancel
          </button>
        </p>
      ) : (
        <button type="button" onClick={() => setConfirming(true)}>
          Decide the call
        </button>
      )}
    </>
  );
}

export default function Decision() {
  const { callId } = useParams();
  const [data, error, reload] = useLoad(`calls/${callId}/decision`);

  if (error) return <p role="alert">{error}</p>;
  if (!data) return <p>Loading…</p>;

  return (
    <>
      <h1>Decision: {data.title}</h1>
      {data.decided ? (
        <table>
          <caption>This call has been decided</caption>
          <thead>
            <tr>
              <th scope="col">Proposal</th>
              <th scope="col">Average</th>
              <th scope="col">Outcome</th>
              <th scope="col">Awarded</th>
            </tr>
          </thead>
          <tbody>
            {data.decided_proposals.map((p) => (
              <tr key={p.id}>
                <td>{p.title}</td>
                <td>{p.average}</td>
                <td>{p.state}</td>
                <td>{p.awarded_amount}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : data.before_deadline ? (
        <p>The call can be decided after its deadline.</p>
      ) : data.still_under_review.length > 0 ? (
        <>
          <p>These proposals are still under review:</p>
          <ul>
            {data.still_under_review.map((title) => (
              <li key={title}>{title}</li>
            ))}
          </ul>
        </>
      ) : (
        <Form data={data} onDecided={reload} />
      )}
    </>
  );
}
