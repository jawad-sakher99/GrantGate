import { Link } from "react-router";

import { useLoad } from "../useLoad.js";
import { AttachForm, DownloadLink } from "./Attachment.jsx";

export default function MyProposals() {
  const [proposals, error, reload] = useLoad("proposals");

  // Proposals the user only reviews are listed under My reviews, not here.
  const team = proposals?.filter((p) => p.is_mine || p.is_coinvestigator);

  return (
    <>
      <h1>My proposals</h1>
      {error && <p role="alert">{error}</p>}
      {team?.length === 0 && <p>No proposals yet.</p>}
      {team?.map((p) => (
        <article key={p.id}>
          <h2>{p.title}</h2>
          <p>
            {p.call_title} · {p.requested_budget} · {p.state.replace("_", " ")}
            {!p.is_mine && ` · PI: ${p.pi.full_name}`}
          </p>
          {p.has_attachment && (
            <p>
              <DownloadLink proposalId={p.id} />
            </p>
          )}
          {p.is_mine && (p.state === "submitted" || p.state === "returned") && (
            <AttachForm proposal={p} onDone={reload} />
          )}
          {p.awarded_amount && <p>Awarded {p.awarded_amount}</p>}
          {p.is_mine && (p.state === "awarded" || p.state === "declined") && (
            <p>
              <Link to={`/proposals/${p.id}/reviews`}>Read the reviews</Link>
            </p>
          )}
          {p.state === "returned" && (
            <p>
              Returned: {p.return_reason}{" "}
              {p.is_mine && <Link to={`/proposals/${p.id}/edit`}>Edit and resubmit</Link>}
            </p>
          )}
        </article>
      ))}
    </>
  );
}
