import { useState } from "react";

import { api } from "../api.js";
import { useLoad } from "../useLoad.js";

// Screen 3. Greying out is only a hint; the server rejects ineligible reviewers.
function Panel({ proposal }) {
  const [data, loadError, reload] = useLoad(`proposals/${proposal.id}/candidates`);
  const [error, setError] = useState("");

  async function act(path, body) {
    try {
      await api(path, body);
      setError("");
      reload();
    } catch (failure) {
      setError(failure.message);
    }
  }

  if (!data) return loadError ? <p role="alert">{loadError}</p> : <p>Loading…</p>;
  const active = data.assignments.filter((a) => a.status !== "cancelled");

  return (
    <>
      <p>
        Reviewers: {active.length} of {data.reviewers_per_proposal}
      </p>
      <ul>
        {data.assignments.map((a) => (
          <li key={a.id}>
            {a.reviewer} · due {a.due_date} · {a.status}{" "}
            {a.status === "overdue" && (
              <button type="button" onClick={() => act(`assignments/${a.id}/cancel`, {})}>
                Remove {a.reviewer} so another can be assigned
              </button>
            )}
          </li>
        ))}
      </ul>
      {error && <p role="alert">{error}</p>}
      <table>
        <caption>Candidate reviewers for {proposal.title}</caption>
        <thead>
          <tr>
            <th scope="col">Name</th>
            <th scope="col">Department</th>
            <th scope="col">Load</th>
            <th scope="col">Action</th>
          </tr>
        </thead>
        <tbody>
          {data.candidates.map((c) => (
            <tr key={c.id} className={c.eligible ? undefined : "excluded"}>
              <td>{c.full_name}</td>
              <td>{c.department}</td>
              <td>
                {c.load} of {data.load_limit}
              </td>
              <td>
                {c.eligible ? (
                  <button
                    type="button"
                    onClick={() => act(`proposals/${proposal.id}/assignments`, { reviewer: c.id })}
                  >
                    Assign {c.full_name}
                  </button>
                ) : (
                  c.reason
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

export default function Reviewers({ proposal }) {
  const [open, setOpen] = useState(false);

  return (
    <section>
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
        Reviewers
      </button>
      {open && <Panel proposal={proposal} />}
    </section>
  );
}
