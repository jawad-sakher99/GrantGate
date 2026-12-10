import { useState } from "react";
import { Link } from "react-router";

import { api } from "../api.js";
import { useLoad } from "../useLoad.js";
import Report from "./Report.jsx";

function OpenCallForm({ onOpened }) {
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      await api("calls", Object.fromEntries(new FormData(form)));
      form.reset();
      setError("");
      onOpened();
    } catch (failure) {
      setError(failure.message);
    }
  }

  return (
    <form className="stack" onSubmit={submit}>
      <h2>Open a call</h2>
      <label>
        Title <input name="title" required maxLength={200} />
      </label>
      <label>
        Description <textarea name="description" maxLength={5000} />
      </label>
      <label>
        Deadline <input name="deadline" type="date" required />
      </label>
      <label>
        Budget cap per proposal <input name="budget_cap" type="number" step="0.01" required />
      </label>
      <label>
        Total fund <input name="total_fund" type="number" step="0.01" required />
      </label>
      {error && <p role="alert">{error}</p>}
      <button type="submit">Open call</button>
    </form>
  );
}

export default function Calls({ me }) {
  const [calls, error, reload] = useLoad("calls");

  return (
    <>
      <h1>Calls</h1>
      {error && <p role="alert">{error}</p>}
      {calls?.length === 0 && <p>No calls yet.</p>}
      {calls?.length > 0 && (
        <table>
          <thead>
            <tr>
              <th scope="col">Title</th>
              <th scope="col">Deadline</th>
              <th scope="col">Cap</th>
              <th scope="col">Fund</th>
              <th scope="col">Status</th>
            </tr>
          </thead>
          <tbody>
            {calls.map((call) => (
              <tr key={call.id}>
                <td>
                  {me.role === "officer" || me.role === "dean" ? (
                    <Link to={`/calls/${call.id}`}>{call.title}</Link>
                  ) : (
                    call.title
                  )}
                  {me.role === "researcher" && call.is_open && (
                    <>
                      {" "}
                      <Link to={`/calls/${call.id}/submit`}>Submit a proposal</Link>
                    </>
                  )}
                </td>
                <td>{call.deadline}</td>
                <td>{call.budget_cap}</td>
                <td>{call.total_fund}</td>
                <td>{call.decided ? "Decided" : call.is_open ? "Open" : "Closed"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {(me.role === "officer" || me.role === "dean") &&
        calls?.map((call) => (
          <section key={call.id}>
            <h2>{call.title}: summary</h2>
            <Report callId={call.id} />
          </section>
        ))}
      {me.role === "officer" && <OpenCallForm onOpened={reload} />}
    </>
  );
}
