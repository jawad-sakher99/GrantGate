from django.conf import settings
from django.db import models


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
