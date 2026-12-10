from django.db import transaction

import audit
from grants import rules
from grants.models import Proposal, State

from .submission import check_fields, set_coinvestigators


def _locked(pk, target):
    """Lock the proposal, so two screening actions cannot both pass the state check."""
    proposal = Proposal.objects.select_for_update().get(pk=pk)
    if proposal.call.decided:  # read after the lock, so a decision just made is seen
        raise rules.RuleViolation("already_decided", "This call has already been decided.", 409)
    rules.check_transition(proposal.state, target)
    return proposal


@transaction.atomic
def accept(actor, pk):
    proposal = _locked(pk, State.UNDER_REVIEW)
    proposal.state = State.UNDER_REVIEW
    proposal.save(update_fields=["state"])
    audit.record(actor, "proposal.accepted", proposal)
    return proposal


@transaction.atomic
def send_back(actor, pk, reason):
    rules.check_return_reason(reason)
    proposal = _locked(pk, State.RETURNED)
    proposal.state = State.RETURNED
    proposal.return_reason = reason.strip()
    proposal.save(update_fields=["state", "return_reason"])
    audit.record(actor, "proposal.returned", proposal, {"reason": proposal.return_reason})
    return proposal


@transaction.atomic
def resubmit(actor, pk, *, title, abstract, requested_budget, coinvestigators=()):
    proposal = Proposal.objects.select_for_update().get(pk=pk)
    if proposal.pi_id != actor.pk:
        raise rules.RuleViolation("not_the_pi", "Only the PI can resubmit this proposal.", 403)
    rules.check_transition(proposal.state, State.SUBMITTED)
    users = check_fields(
        proposal.call,
        actor,
        requested_budget=requested_budget,
        coinvestigators=list(coinvestigators),
    )
    proposal.title, proposal.abstract = title, abstract
    proposal.requested_budget = requested_budget
    proposal.pi_department = actor.department
    proposal.state, proposal.return_reason = State.SUBMITTED, ""
    # submitted_at keeps the first submission time, which breaks ties at the decision.
    proposal.save()
    set_coinvestigators(proposal, users)
    audit.record(actor, "proposal.resubmitted", proposal)
    return proposal
