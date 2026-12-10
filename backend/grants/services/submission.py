from django.db import IntegrityError, transaction
from django.db.models import Q

import audit
from accounts.models import Role, User
from grants import clock, rules
from grants.models import Assignment, CoInvestigator, Proposal


def visible_proposals(user):
    """The only place that decides which proposals a user may see."""
    proposals = Proposal.objects.all()
    if user.role in (Role.OFFICER, Role.DEAN):
        return proposals
    if user.role == Role.RESEARCHER:
        mine = CoInvestigator.objects.filter(user=user).values("proposal")
        reviewing = Assignment.objects.filter(reviewer=user, status__in=Assignment.ACTIVE).values(
            "proposal"
        )
        return proposals.filter(Q(pi=user) | Q(pk__in=mine) | Q(pk__in=reviewing))
    return proposals.none()


def check_fields(call, pi, *, requested_budget, coinvestigators):
    """Rules shared by submission and resubmission. Returns the co-investigator users."""
    rules.check_call_open(call.deadline, call.decided, clock.today())
    rules.check_budget(requested_budget, call.budget_cap)
    rules.check_coinvestigators(pi.pk, coinvestigators, call.max_coinvestigators)
    users = list(User.objects.filter(pk__in=coinvestigators, role=Role.RESEARCHER))
    if len(users) != len(coinvestigators):
        raise rules.RuleViolation(
            "unknown_coinvestigator", "Every co-investigator must be a registered researcher."
        )
    return users


def set_coinvestigators(proposal, users):
    proposal.coinvestigators.all().delete()
    CoInvestigator.objects.bulk_create(CoInvestigator(proposal=proposal, user=u) for u in users)


@transaction.atomic
def attach(actor, pk, upload):
    """Add or replace the optional PDF of a proposal."""
    proposal = Proposal.objects.select_for_update().get(pk=pk)
    if proposal.pi_id != actor.pk:
        raise rules.RuleViolation("not_the_pi", "Only the PI can attach a file.", 403)
    rules.check_can_attach(proposal.state)
    rules.check_call_open(proposal.call.deadline, proposal.call.decided, clock.today())
    head = upload.read(5)
    upload.seek(0)
    rules.check_attachment(upload.name, upload.size, head)

    storage, old = proposal.attachment.storage, proposal.attachment.name
    proposal.attachment = upload  # stored under a random name; the sent name is not kept
    proposal.save(update_fields=["attachment"])
    audit.record(actor, "proposal.attached", proposal)
    if old:
        transaction.on_commit(lambda: storage.delete(old))
    return proposal


@transaction.atomic
def submit(actor, call, *, title, abstract, requested_budget, coinvestigators=()):
    users = check_fields(
        call, actor, requested_budget=requested_budget, coinvestigators=list(coinvestigators)
    )
    try:
        with transaction.atomic():
            proposal = Proposal.objects.create(
                call=call,
                pi=actor,
                pi_department=actor.department,
                title=title,
                abstract=abstract,
                requested_budget=requested_budget,
                submitted_at=clock.now(),
            )
    except IntegrityError as error:
        if "one_proposal_per_pi_per_call" not in str(error):
            raise
        raise rules.RuleViolation(
            "already_submitted", "You already have a proposal in this call.", 409
        ) from error
    set_coinvestigators(proposal, users)
    audit.record(actor, "proposal.submitted", proposal)
    return proposal
