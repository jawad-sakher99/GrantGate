"""Submitting a review."""

from django.db import transaction

import audit
from grants import clock, rules
from grants.models import Assignment, Status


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
    assignment = Assignment.objects.select_for_update().get(pk=pk)
    if assignment.status == Status.ASSIGNED and clock.today() > assignment.due_date:
        assignment.status = Status.OVERDUE
        assignment.overdue_flagged_at = clock.now()
        assignment.save(update_fields=["status", "overdue_flagged_at"])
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
    return True
