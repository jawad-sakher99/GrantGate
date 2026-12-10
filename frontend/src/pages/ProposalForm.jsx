import { useState } from "react";
import { useNavigate, useParams } from "react-router";

import { api } from "../api.js";
import { useLoad } from "../useLoad.js";

// Screen 2. The limit on the picker is a convenience; the server enforces it.
function Fields({ call, researchers, proposal, path }) {
  const navigate = useNavigate();
  const [chosen, setChosen] = useState(proposal?.coinvestigators.map((c) => c.id) ?? []);
  const [error, setError] = useState("");
  const full = chosen.length >= call.max_coinvestigators;

  async function submit(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    try {
      await api(path, { ...values, coinvestigators: chosen });
      navigate("/proposals");
    } catch (failure) {
      setError(failure.message);
    }
  }

  return (
    <form className="stack" onSubmit={submit}>
      <p>
        {call.title} · deadline {call.deadline}
      </p>
      <label>
        Title <input name="title" required maxLength={300} defaultValue={proposal?.title} />
      </label>
      <label>
        Abstract
        <textarea name="abstract" required maxLength={5000} defaultValue={proposal?.abstract} />
      </label>
      <label>
        Requested budget (cap {call.budget_cap})
        <input
          name="requested_budget"
          type="number"
          step="0.01"
          required
          defaultValue={proposal?.requested_budget}
        />
      </label>
      <fieldset>
        <legend>
          Co-investigators ({chosen.length} of {call.max_coinvestigators})
        </legend>
        {researchers.map((person) => (
          <label key={person.id}>
            <input
              type="checkbox"
              checked={chosen.includes(person.id)}
              disabled={full && !chosen.includes(person.id)}
              onChange={(event) =>
                setChosen(
                  event.target.checked
                    ? [...chosen, person.id]
                    : chosen.filter((id) => id !== person.id),
                )
              }
            />
            {person.full_name} ({person.department})
          </label>
        ))}
      </fieldset>
      {error && <p role="alert">{error}</p>}
      <button type="submit">{proposal ? "Resubmit" : "Submit proposal"}</button>
    </form>
  );
}

export function NewProposal() {
  const { callId } = useParams();
  const [call, callError] = useLoad(`calls/${callId}`);
  const [researchers, listError] = useLoad("researchers");
  const error = callError || listError;

  return (
    <>
      <h1>Submit a proposal</h1>
      {error && <p role="alert">{error}</p>}
      {call && researchers && (
        <Fields call={call} researchers={researchers} path={`calls/${callId}/proposals`} />
      )}
    </>
  );
}

function Resubmit({ proposal }) {
  const [call, callError] = useLoad(`calls/${proposal.call}`);
  const [researchers, listError] = useLoad("researchers");
  const error = callError || listError;

  return (
    <>
      <h1>Resubmit a proposal</h1>
      <p>Returned: {proposal.return_reason}</p>
      {error && <p role="alert">{error}</p>}
      {call && researchers && (
        <Fields
          call={call}
          researchers={researchers}
          proposal={proposal}
          path={`proposals/${proposal.id}/resubmit`}
        />
      )}
    </>
  );
}

export function EditProposal() {
  const { id } = useParams();
  const [proposal, error] = useLoad(`proposals/${id}`);

  if (error) return <p role="alert">{error}</p>;
  return proposal ? <Resubmit proposal={proposal} /> : <p>Loading…</p>;
}
