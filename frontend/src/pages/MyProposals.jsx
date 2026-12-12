import { Link } from "react-router";

import {
  Banner,
  ButtonLink,
  Card,
  EmptyState,
  PageHeader,
  Skeleton,
  StateBadge,
} from "../components";
import { money } from "../format.js";
import { useLoad } from "../useLoad.js";
import { AttachForm, DownloadLink } from "./Attachment.jsx";

export default function MyProposals() {
  const [proposals, error, reload] = useLoad("proposals");

  // Proposals the user only reviews are listed under My reviews, not here.
  const team = proposals?.filter((p) => p.is_mine || p.is_coinvestigator);

  return (
    <>
      <PageHeader
        title="My proposals"
        crumbs={[{ label: "Home", to: "/" }, { label: "My proposals" }]}
      />
      {error && <Banner tone="danger">{error}</Banner>}
      {!proposals && !error && <Skeleton lines={5} />}
      {team?.length === 0 && (
        <Card>
          <EmptyState
            title="No proposals yet"
            action={
              <ButtonLink variant="primary" to="/">
                See the open calls
              </ButtonLink>
            }
          >
            Choose an open call and submit your first proposal.
          </EmptyState>
        </Card>
      )}
      {team?.map((p) => (
        <article className="proposal stack" key={p.id}>
          <div className="row row--between">
            <h2>{p.title}</h2>
            <StateBadge state={p.state} />
          </div>
          <dl className="facts">
            <dt>Call</dt>
            <dd>{p.call_title}</dd>
            <dt>Requested</dt>
            <dd className="num">{money(p.requested_budget)}</dd>
            {!p.is_mine && (
              <>
                <dt>PI</dt>
                <dd>{p.pi.full_name}</dd>
              </>
            )}
            {p.awarded_amount && (
              <>
                <dt>Awarded</dt>
                <dd className="num">{money(p.awarded_amount)}</dd>
              </>
            )}
          </dl>
          {p.state === "returned" && (
            <Banner tone="warn" title="Returned by the Deanship">
              <span>{p.return_reason}</span>
              {p.is_mine && <Link to={`/proposals/${p.id}/edit`}>Edit and resubmit</Link>}
            </Banner>
          )}
          {p.has_attachment && <DownloadLink proposalId={p.id} />}
          {p.is_mine && (p.state === "submitted" || p.state === "returned") && (
            <AttachForm proposal={p} onDone={reload} />
          )}
          {p.is_mine && (p.state === "awarded" || p.state === "declined") && (
            <div>
              <ButtonLink variant="primary" to={`/proposals/${p.id}/reviews`}>
                Read the reviews
              </ButtonLink>
            </div>
          )}
        </article>
      ))}
    </>
  );
}
