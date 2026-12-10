from uuid import uuid4

from django.conf import settings
from django.db import models
from django.db.models.functions import Length
from django.db.models.lookups import GreaterThanOrEqual


class Call(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    deadline = models.DateField()  # closes at the end of this day, Asia/Amman
    budget_cap = models.DecimalField(max_digits=12, decimal_places=2)
    total_fund = models.DecimalField(max_digits=12, decimal_places=2)

    # Copied from config/call_rules.json when the call is created, then never changed.
    min_average = models.DecimalField(max_digits=4, decimal_places=2)
    load_limit = models.PositiveSmallIntegerField()
    review_days = models.PositiveSmallIntegerField()
    reminder_days_before = models.PositiveSmallIntegerField()
    max_coinvestigators = models.PositiveSmallIntegerField()
    reviewers_per_proposal = models.PositiveSmallIntegerField()
    rules_version = models.CharField(max_length=40)

    decided = models.BooleanField(default=False)
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(budget_cap__gt=0), name="call_cap_positive"),
            models.CheckConstraint(
                condition=models.Q(total_fund__gte=models.F("budget_cap")),
                name="call_fund_covers_cap",
            ),
        ]

    def __str__(self):
        return self.title


class State(models.TextChoices):
    SUBMITTED = "submitted"
    RETURNED = "returned"
    UNDER_REVIEW = "under_review"
    REVIEWED = "reviewed"
    AWARDED = "awarded"
    DECLINED = "declined"
    WITHDRAWN = "withdrawn"


def attachment_path(proposal, filename):
    # A random name: nothing the user typed reaches the file system.
    return f"attachments/{uuid4().hex}.pdf"


class Proposal(models.Model):
    attachment = models.FileField(upload_to=attachment_path, blank=True)
    call = models.ForeignKey(Call, on_delete=models.PROTECT, related_name="proposals")
    pi = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="proposals"
    )
    # The PI's department at submission, so a later transfer does not change the conflict rule.
    pi_department = models.ForeignKey(
        "accounts.Department", on_delete=models.PROTECT, related_name="+"
    )
    title = models.CharField(max_length=300)
    abstract = models.TextField()
    requested_budget = models.DecimalField(max_digits=12, decimal_places=2)
    state = models.CharField(max_length=20, choices=State, default=State.SUBMITTED)
    return_reason = models.TextField(blank=True)
    average = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    awarded_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    submitted_at = models.DateTimeField()
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["call", "pi"], name="one_proposal_per_pi_per_call"),
            models.CheckConstraint(
                condition=models.Q(requested_budget__gt=0), name="proposal_budget_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(awarded_amount__isnull=True)
                | models.Q(awarded_amount__lte=models.F("requested_budget")),
                name="proposal_award_within_budget",
            ),
            models.CheckConstraint(
                condition=models.Q(state__in=State.values), name="proposal_state_valid"
            ),
        ]

    def __str__(self):
        return self.title


class CoInvestigator(models.Model):
    proposal = models.ForeignKey(Proposal, on_delete=models.CASCADE, related_name="coinvestigators")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["proposal", "user"], name="coinvestigator_once")
        ]

    def __str__(self):
        return f"{self.user} on {self.proposal}"


class Status(models.TextChoices):
    ASSIGNED = "assigned"
    SUBMITTED = "submitted"
    OVERDUE = "overdue"
    DECLINED = "declined"
    CANCELLED = "cancelled"


def _score_ok(field):
    return models.Q(**{f"{field}__isnull": True}) | models.Q(**{f"{field}__range": (1, 10)})


class Assignment(models.Model):
    ACTIVE = (Status.ASSIGNED, Status.SUBMITTED, Status.OVERDUE)

    proposal = models.ForeignKey(Proposal, on_delete=models.PROTECT, related_name="assignments")
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    # Copied so the database can check the conflict rules (ADR-03). A trigger keeps them true.
    pi = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    pi_department = models.ForeignKey(
        "accounts.Department", on_delete=models.PROTECT, related_name="+"
    )
    reviewer_department = models.ForeignKey(
        "accounts.Department", on_delete=models.PROTECT, related_name="+"
    )
    assigned_at = models.DateTimeField()
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status, default=Status.ASSIGNED)
    merit = models.PositiveSmallIntegerField(null=True, blank=True)
    feasibility = models.PositiveSmallIntegerField(null=True, blank=True)
    impact = models.PositiveSmallIntegerField(null=True, blank=True)
    comment = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    overdue_flagged_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["proposal", "reviewer"], name="reviewer_once"),
            models.CheckConstraint(
                condition=~models.Q(reviewer=models.F("pi")), name="assignment_reviewer_not_pi"
            ),
            models.CheckConstraint(
                condition=~models.Q(reviewer_department=models.F("pi_department")),
                name="assignment_other_department",
            ),
            models.CheckConstraint(condition=_score_ok("merit"), name="assignment_merit_range"),
            models.CheckConstraint(
                condition=_score_ok("feasibility"), name="assignment_feasibility_range"
            ),
            models.CheckConstraint(condition=_score_ok("impact"), name="assignment_impact_range"),
            models.CheckConstraint(
                condition=~models.Q(status=Status.SUBMITTED)
                | models.Q(
                    GreaterThanOrEqual(Length("comment"), 50),
                    merit__isnull=False,
                    feasibility__isnull=False,
                    impact__isnull=False,
                ),
                name="assignment_submitted_is_complete",
            ),
        ]

    def __str__(self):
        return f"assignment {self.pk} on proposal {self.proposal_id}"


class PiReview(models.Model):
    """What a PI may read: the database view pi_review_view, which has no reviewer columns."""

    pk = models.CompositePrimaryKey("proposal_id", "review_number")
    proposal_id = models.BigIntegerField()
    review_number = models.IntegerField()
    merit = models.PositiveSmallIntegerField()
    feasibility = models.PositiveSmallIntegerField()
    impact = models.PositiveSmallIntegerField()
    comment = models.TextField()

    class Meta:
        managed = False
        db_table = "pi_review_view"

    def __str__(self):
        return f"review {self.review_number} of proposal {self.proposal_id}"
