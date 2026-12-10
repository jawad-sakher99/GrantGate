import { useParams } from "react-router";

import { useLoad } from "../useLoad.js";

export default function PiReviews() {
  const { id } = useParams();
  const [proposal, proposalError] = useLoad(`proposals/${id}`);
  const [reviews, reviewsError] = useLoad(`proposals/${id}/reviews`);
  const error = proposalError || reviewsError;

  return (
    <>
      <h1>Reviews{proposal && `: ${proposal.title}`}</h1>
      {proposal && (
        <p>
          Decision: {proposal.state}
          {proposal.awarded_amount && `, ${proposal.awarded_amount}`}
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      {reviews?.length === 0 && <p>There are no reviews for this proposal.</p>}
      {reviews?.map((r) => (
        <article key={r.review_number}>
          <h2>Review {r.review_number}</h2>
          <p>
            Merit {r.merit} · Feasibility {r.feasibility} · Impact {r.impact}
          </p>
          <p>{r.comment}</p>
        </article>
      ))}
    </>
  );
}
