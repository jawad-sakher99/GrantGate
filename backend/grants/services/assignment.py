"""Assigning reviewers: the conflict-of-interest and load rules."""

from datetime import timedelta

from django.db import transaction
from django.db.models import Count, Q

import audit
from accounts.models import Role, User
from grants import clock, rules
from grants.models import Assignment, Proposal, State, Status
from notifications import emails


def _reviewers():
    return User.objects.filter(role=Role.RESEARCHER)


def _loads(call):
    """Active assignments per reviewer in this call."""
    rows = (
        Assignment.objects.filter(proposal__call=call, status__in=Assignment.ACTIVE)
        .values("reviewer")
        .annotate(n=Count("id"))
    )
    return {row["reviewer"]: row["n"] for row in rows}


def _problem(proposal, reviewer, *, coinvestigators, assigned, load):
    return rules.reviewer_problem(
        reviewer_id=reviewer.pk,
        reviewer_department=reviewer.department_id,
        pi_id=proposal.pi_id,
        pi_department=proposal.pi_department_id,
        coinvestigator_ids=coinvestigators,
        already_assigned=reviewer.pk in assigned,
        load=load,
        load_limit=proposal.call.load_limit,
    )


def candidates(proposal):
    """Every reviewer, with the reason when they cannot take this proposal."""
    coinvestigators = set(proposal.coinvestigators.values_list("user_id", flat=True))
    assigned = set(proposal.assignments.values_list("reviewer_id", flat=True))
    loads = _loads(proposal.call)
    result = []
    for reviewer in _reviewers().select_related("department").order_by("full_name"):
        load = loads.get(reviewer.pk, 0)
        problem = _problem(
            proposal,
            reviewer,
            coinvestigators=coinvestigators,
            assigned=assigned,
            load=load,
        )
        result.append(
            {
                "id": reviewer.pk,
                "full_name": reviewer.full_name,
                "department": reviewer.department.name,
                "load": load,
                "eligible": problem is None,
                "reason": problem[1] if problem else "",
            }
        )
    return result


@transaction.atomic
def assign(actor, proposal_pk, reviewer_id):
    # Lock order: proposal, then reviewer. The reviewer lock stops two officers from
    # both seeing room under the load limit.
    proposal = Proposal.objects.select_for_update().get(pk=proposal_pk)
    if proposal.state != State.UNDER_REVIEW:
        raise rules.RuleViolation(
            "invalid_state", "Reviewers are assigned while a proposal is under review.", 409
        )
    reviewer = _reviewers().select_for_update().filter(pk=reviewer_id).first()
    if reviewer is None:
        raise rules.RuleViolation("unknown_reviewer", "The reviewer must be a researcher.")

    load = Assignment.objects.filter(
        Q(proposal__call=proposal.call_id), reviewer=reviewer, status__in=Assignment.ACTIVE
    ).count()
    problem = _problem(
        proposal,
        reviewer,
        coinvestigators=set(proposal.coinvestigators.values_list("user_id", flat=True)),
        assigned=set(proposal.assignments.values_list("reviewer_id", flat=True)),
        load=load,
    )
    if problem:
        code, reason = problem
        raise rules.RuleViolation(code, f"This reviewer cannot be assigned: {reason}.", 409)
    rules.check_reviewer_count(
        proposal.assignments.filter(status__in=Assignment.ACTIVE).count(),
        proposal.call.reviewers_per_proposal,
    )

    now = clock.now()
    assignment = Assignment.objects.create(
        proposal=proposal,
        reviewer=reviewer,
        pi_id=proposal.pi_id,
        pi_department_id=proposal.pi_department_id,
        reviewer_department_id=reviewer.department_id,
        assigned_at=now,
        due_date=now.date() + timedelta(days=proposal.call.review_days),
    )
    audit.record(actor, "assignment.created", assignment, {"proposal": proposal.pk})
    # Only after commit, so a rolled-back assignment never sends a request.
    transaction.on_commit(lambda: emails.review_requested(assignment))
    return assignment


@transaction.atomic
def cancel_overdue(actor, pk):
    """Free the place of a reviewer who missed the date, so another can be assigned."""
    assignment = Assignment.objects.select_for_update().get(pk=pk)
    if assignment.status != Status.OVERDUE:
        raise rules.RuleViolation("not_overdue", "Only an overdue review can be cancelled.", 409)
    assignment.status = Status.CANCELLED
    assignment.save(update_fields=["status"])
    audit.record(actor, "assignment.cancelled", assignment)
    return assignment
