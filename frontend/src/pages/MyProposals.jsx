import { Link } from "react-router";

import { useLoad } from "../useLoad.js";

export default function MyProposals() {
  const [proposals, error] = useLoad("proposals");

  return (
    <>
      <h1>My proposals</h1>
      {error && <p role="alert">{error}</p>}
      {proposals?.length === 0 && <p>No proposals yet.</p>}
      {proposals?.map((p) => (
        <article key={p.id}>
          <h2>{p.title}</h2>
          <p>
            {p.call_title} · {p.requested_budget} · {p.state.replace("_", " ")}
            {!p.is_mine && ` · PI: ${p.pi.full_name}`}
          </p>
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
