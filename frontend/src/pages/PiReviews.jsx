import { useParams } from "react-router";

import { Banner, Card, EmptyState, PageHeader, Skeleton, StateBadge } from "../components";
import { money } from "../format.js";
import { useLoad } from "../useLoad.js";

const SCORES = [
  ["merit", "Merit"],
  ["feasibility", "Feasibility"],
  ["impact", "Impact"],
];

export default function PiReviews() {
  const { id } = useParams();
  const [proposal, proposalError] = useLoad(`proposals/${id}`);
  const [reviews, reviewsError] = useLoad(`proposals/${id}/reviews`);
  const error = proposalError || reviewsError;

  return (
    <>
      <PageHeader
        title={`Reviews${proposal ? `: ${proposal.title}` : ""}`}
        crumbs={[{ label: "My proposals", to: "/proposals" }, { label: "Reviews" }]}
        subtitle="Reviews are anonymous: you never see who wrote them."
      />
      {error && <Banner tone="danger">{error}</Banner>}
      {!proposal && !error && <Skeleton lines={3} />}
      {proposal && (
        <Card title="Decision">
          <div className="row">
            <StateBadge state={proposal.state} />
            {proposal.awarded_amount && (
              <span className="stat__value num">{money(proposal.awarded_amount)}</span>
            )}
          </div>
        </Card>
      )}
      {reviews?.length === 0 && (
        <Card>
          <EmptyState title="There are no reviews for this proposal">
            Reviews appear here once the reviewers have submitted them.
          </EmptyState>
        </Card>
      )}
      {reviews?.map((r) => (
        <article className="review-card" key={r.review_number}>
          <h2>Review {r.review_number}</h2>
          <div className="review-card__scores">
            {SCORES.map(([key, label]) => (
              <div className="score" key={key}>
                <span className="score__value num">{r[key]}</span>
                <span className="small muted">{label}</span>
              </div>
            ))}
          </div>
          <p>{r.comment}</p>
        </article>
      ))}
    </>
  );
}
