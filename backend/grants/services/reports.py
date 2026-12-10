"""The call report for the research officer and the dean (FR-12)."""

from decimal import Decimal

from django.db.models import Count, Sum

from grants.models import Assignment, State, Status

from .assignment import candidates


def call_report(call):
    by_state = dict(call.proposals.values_list("state").annotate(n=Count("id")).order_by())
    totals = call.proposals.aggregate(
        requested=Sum("requested_budget", default=Decimal("0.00")),
        awarded=Sum("awarded_amount", default=Decimal("0.00")),
    )
    overdue = Assignment.objects.filter(proposal__call=call, status=Status.OVERDUE).select_related(
        "proposal", "reviewer"
    )
    return {
        "counts": {state: by_state.get(state, 0) for state in State.values},
        "requested_total": f"{totals['requested']:.2f}",
        "awarded_total": f"{totals['awarded']:.2f}",
        "overdue": [
            {"proposal": a.proposal.title, "reviewer": a.reviewer.full_name, "due_date": a.due_date}
            for a in overdue.order_by("due_date", "id")
        ],
        "unassignable": unassignable(call),
    }


def unassignable(call):
    """Under review, short of reviewers, and nobody eligible is left."""
    short = call.proposals.filter(state=State.UNDER_REVIEW).select_related("call")
    return [
        p.title
        for p in short.order_by("submitted_at", "id")
        if p.assignments.filter(status__in=Assignment.ACTIVE).count() < call.reviewers_per_proposal
        and not any(c["eligible"] for c in candidates(p))
    ]
