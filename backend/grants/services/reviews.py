"""Submitting a review."""

from django.db import transaction

import audit
from grants import clock, rules
from grants.models import Assignment, PiReview, Proposal, State, Status


class NotYourAssignment(rules.RuleViolation):
    def __init__(self):
        super().__init__("not_your_assignment", "This review is assigned to someone else.", 403)


def own_assignment(actor, pk):
    """The assignment, only for its reviewer (AC-07.5)."""
    assignment = Assignment.objects.select_related("proposal__call").get(pk=pk)
    if assignment.reviewer_id != actor.pk:
        raise NotYourAssignment
    return assignment


def submit_review(actor, pk, *, merit, feasibility, impact, comment):
    own_assignment(actor, pk)
    if not _save(actor, pk, merit, feasibility, impact, comment.strip()):
        # Raised outside the transaction, so the overdue mark is kept.
        raise rules.RuleViolation("overdue", "The due date for this review has passed.", 409)
    return own_assignment(actor, pk)


@transaction.atomic
def _save(actor, pk, merit, feasibility, impact, comment):
    """False when the review is late; the assignment is then marked overdue."""
    # Lock the proposal first, so two last reviews cannot both miss the third.
    proposal = Proposal.objects.select_for_update().get(assignments=pk)
    assignment = Assignment.objects.select_for_update().get(pk=pk)
    if assignment.status == Status.ASSIGNED and clock.today() > assignment.due_date:
        assignment.status = Status.OVERDUE
        # overdue_flagged_at stays empty so the hourly job still alerts the officer.
        assignment.save(update_fields=["status"])
        audit.record(actor, "review.overdue", assignment)
        return False
    if assignment.status == Status.OVERDUE:
        return False
    if assignment.status != Status.ASSIGNED:
        raise rules.RuleViolation("not_open", "This review can no longer be submitted.", 409)

    rules.check_scores(merit, feasibility, impact)
    rules.check_comment(comment)
    assignment.merit, assignment.feasibility, assignment.impact = merit, feasibility, impact
    assignment.comment = comment
    assignment.status = Status.SUBMITTED
    assignment.submitted_at = clock.now()
    assignment.save(
        update_fields=["merit", "feasibility", "impact", "comment", "status", "submitted_at"]
    )
    audit.record(actor, "review.submitted", assignment)
    _mark_reviewed_if_complete(actor, proposal)
    return True


def _mark_reviewed_if_complete(actor, proposal):
    done = list(proposal.assignments.filter(status=Status.SUBMITTED))
    if len(done) < proposal.call.reviewers_per_proposal:
        return
    rules.check_transition(proposal.state, State.REVIEWED)
    proposal.state = State.REVIEWED
    proposal.average = rules.average_score(
        [score for a in done for score in (a.merit, a.feasibility, a.impact)]
    )
    proposal.save(update_fields=["state", "average"])
    audit.record(actor, "proposal.reviewed", proposal, {"average": str(proposal.average)})


def reviews_for_pi(actor, proposal):
    """Scores and comments only, and only after the decision (FR-11, ADR-05)."""
    if proposal.pi_id != actor.pk:
        raise rules.RuleViolation("not_the_pi", "Only the PI can read the reviews.", 403)
    if not proposal.call.decided:
        raise rules.RuleViolation(
            "not_decided", "Reviews can be read after the call is decided.", 409
        )
    return PiReview.objects.filter(proposal_id=proposal.pk).order_by("review_number")
