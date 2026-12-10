import { useState } from "react";
import { Link, useParams } from "react-router";

import { api } from "../api.js";
import { DownloadLink } from "./Attachment.jsx";
import Report from "./Report.jsx";
import Reviewers from "./Reviewers.jsx";
import { useLoad } from "../useLoad.js";

function Screening({ proposal, onDone }) {
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");

  async function act(action, body) {
    try {
      await api(`proposals/${proposal.id}/${action}`, body);
      onDone();
    } catch (failure) {
      setError(failure.message);
    }
  }

  return (
    <div className="stack">
      <button type="button" onClick={() => act("accept", {})}>
        Accept
      </button>
      <label>
        Reason for returning
        <textarea value={reason} maxLength={2000} onChange={(e) => setReason(e.target.value)} />
      </label>
      <button type="button" onClick={() => act("return", { reason })}>
        Return to the PI
      </button>
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

export default function CallProposals({ me }) {
  const { callId } = useParams();
  const [call, callError] = useLoad(`calls/${callId}`);
  const [proposals, listError, reload] = useLoad(`calls/${callId}/proposals`);
  const error = callError || listError;

  return (
    <>
      <h1>{call?.title ?? "Proposals"}</h1>
      {me.role === "dean" && (
        <p>
          <Link to={`/calls/${callId}/decision`}>Decide this call</Link>
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      <Report callId={callId} />
      {proposals?.length === 0 && <p>No proposals yet.</p>}
      {proposals?.map((p) => (
        <article key={p.id}>
          <h2>{p.title}</h2>
          <p>
            PI: {p.pi.full_name} ({p.pi.department}) · {p.requested_budget} ·{" "}
            {p.state.replace("_", " ")}
          </p>
          {p.coinvestigators.length > 0 && (
            <p>Co-investigators: {p.coinvestigators.map((c) => c.full_name).join(", ")}</p>
          )}
          <p>{p.abstract}</p>
          {p.has_attachment && (
            <p>
              <DownloadLink proposalId={p.id} />
            </p>
          )}
          {me.role === "officer" && p.state === "submitted" && (
            <Screening proposal={p} onDone={reload} />
          )}
          {me.role === "officer" && p.state === "under_review" && <Reviewers proposal={p} />}
        </article>
      ))}
    </>
  );
}
