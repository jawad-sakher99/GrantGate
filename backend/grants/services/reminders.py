"""The hourly job (ADR-06). Running it again sends nothing twice."""

from datetime import timedelta

from django.db import transaction

import audit
from accounts.models import Role, User
from grants import clock
from grants.models import Assignment, Status
from notifications import emails


def run():
    """Returns (reminders sent, reviews flagged overdue)."""
    today = clock.today()
    open_reviews = Assignment.objects.filter(status=Status.ASSIGNED, reminder_sent_at__isnull=True)
    reminded = sum(
        _remind(pk, today)
        for pk in open_reviews.filter(due_date__gte=today).values_list("pk", flat=True)
    )
    late = Assignment.objects.filter(
        status__in=[Status.ASSIGNED, Status.OVERDUE],
        overdue_flagged_at__isnull=True,
        due_date__lt=today,
    )
    flagged = sum(_flag(pk) for pk in late.values_list("pk", flat=True))
    return reminded, flagged


def _locked(pk, **conditions):
    """The row, unless it changed or another run holds it."""
    return (
        Assignment.objects.select_for_update(skip_locked=True, of=("self",))
        .select_related("proposal__call", "reviewer")
        .filter(pk=pk, **conditions)
        .first()
    )


@transaction.atomic
def _remind(pk, today):
    task = _locked(pk, status=Status.ASSIGNED, reminder_sent_at__isnull=True)
    if task is None:
        return False
    if today < task.due_date - timedelta(days=task.proposal.call.reminder_days_before):
        return False
    if not emails.review_reminder(task):
        return False  # tried again on the next run
    task.reminder_sent_at = clock.now()
    task.save(update_fields=["reminder_sent_at"])
    return True


@transaction.atomic
def _flag(pk):
    task = _locked(pk, overdue_flagged_at__isnull=True)
    if task is None or task.status not in (Status.ASSIGNED, Status.OVERDUE):
        return False
    task.status = Status.OVERDUE
    officers = User.objects.filter(role=Role.OFFICER)
    sent = [emails.review_overdue(task, officer.email) for officer in officers]
    if any(sent):
        task.overdue_flagged_at = clock.now()
    task.save(update_fields=["status", "overdue_flagged_at"])
    audit.record(None, "review.overdue", task)
    return any(sent)
