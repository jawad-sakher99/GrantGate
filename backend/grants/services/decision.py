"""The dean's decision on a call: one transaction, once (ADR-04, FR-10, FR-18)."""

from decimal import Decimal

from django.db import transaction

import audit
from grants import clock, rules
from grants.models import Call, Proposal, State
from notifications import emails


def _ranked(call):
    """Highest average first; equal averages by earlier submission."""
    return call.proposals.filter(state=State.REVIEWED).order_by("-average", "submitted_at", "id")


def suggest(call, ranked):
    """{proposal id: amount}: eligible proposals in order, while each still fits the fund."""
    total, amounts = Decimal(0), {}
    for proposal in ranked:
        fits = total + proposal.requested_budget <= call.total_fund
        award = proposal.average >= call.min_average and fits
        amounts[proposal.pk] = proposal.requested_budget if award else Decimal(0)
        total += amounts[proposal.pk]
    return amounts


def preview(call):
    ranked = list(_ranked(call).select_related("pi"))
    suggested = suggest(call, ranked)
    blockers = call.proposals.filter(state=State.UNDER_REVIEW).order_by("submitted_at", "id")
    return {
        "call": call.pk,
        "title": call.title,
        "total_fund": str(call.total_fund),
        "min_average": str(call.min_average),
        "decided": call.decided,
        "before_deadline": clock.today() <= call.deadline,
        "still_under_review": [p.title for p in blockers],
        "proposals": [
            {
                "id": p.pk,
                "title": p.title,
                "pi": p.pi.full_name,
                "average": str(p.average),
                "requested_budget": str(p.requested_budget),
                "eligible": p.average >= call.min_average,
                "suggested": str(suggested[p.pk]),
            }
            for p in ranked
        ],
        "decided_proposals": [
            {
                "id": p.pk,
                "title": p.title,
                "state": p.state,
                "average": str(p.average),
                "awarded_amount": str(p.awarded_amount or 0),
            }
            for p in call.proposals.filter(state__in=[State.AWARDED, State.DECLINED]).order_by(
                "-average", "submitted_at", "id"
            )
        ],
    }


@transaction.atomic
def decide(actor, call_pk, awards=None):
    """`awards` maps a proposal id to an amount and replaces the suggestion for that proposal."""
    # The call lock makes a second decision wait and then see `decided`.
    call = Call.objects.select_for_update().get(pk=call_pk)
    # Locking the proposals holds back screening, assignment and reviews until we finish.
    list(call.proposals.select_for_update().order_by("id").values_list("id", flat=True))

    if call.decided:
        raise rules.RuleViolation("already_decided", "This call has already been decided.", 409)
    if clock.today() <= call.deadline:
        raise rules.RuleViolation("before_deadline", "The deadline has not passed yet.", 409)
    waiting = call.proposals.filter(state=State.UNDER_REVIEW).count()
    if waiting:
        raise rules.RuleViolation(
            "reviews_pending",
            f"{waiting} proposal(s) are still under review. Finish their reviews first.",
            409,
        )

    ranked = list(_ranked(call).select_related("pi"))
    amounts = suggest(call, ranked) | (awards or {})
    rules.check_awards(
        amounts,
        {p.pk: (p.requested_budget, p.average) for p in ranked},
        min_average=call.min_average,
        total_fund=call.total_fund,
    )

    now = clock.now()
    for proposal in ranked:
        amount = amounts[proposal.pk]
        state = State.AWARDED if amount else State.DECLINED
        rules.check_transition(proposal.state, state)
        proposal.state = state
        proposal.awarded_amount = amount or None
        proposal.decided_at = now
        proposal.save(update_fields=["state", "awarded_amount", "decided_at"])
        audit.record(actor, f"proposal.{state}", proposal, {"amount": str(amount)})

    call.decided, call.decided_at, call.decided_by = True, now, actor
    call.save(update_fields=["decided", "decided_at", "decided_by"])
    audit.record(actor, "call.decided", call)

    # Sent only after commit, so a rolled-back decision never notifies anyone.
    everyone = list(
        Proposal.objects.filter(call=call).exclude(state=State.WITHDRAWN).select_related("pi")
    )
    transaction.on_commit(lambda: [emails.decision_made(p) for p in everyone])
    return call
