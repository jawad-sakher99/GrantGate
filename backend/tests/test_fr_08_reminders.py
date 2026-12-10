from datetime import timedelta

import pytest
from django.core import mail
from django.core.management import call_command

from grants import clock, rules
from grants.models import Status
from grants.services import assignment, reminders, reviews, screening, submission

pytestmark = pytest.mark.django_db


@pytest.fixture
def proposal(make_user, officer, open_call):
    pi = make_user("pi", department="PI-DEPT")
    created = submission.submit(pi, open_call, title="Soil", abstract="A", requested_budget=1)
    return screening.accept(officer, created.pk)


@pytest.fixture
def task(proposal, officer, make_user):
    reviewer = make_user("reviewer", department="OTHER")
    return assignment.assign(officer, proposal.pk, reviewer.pk)


def run_on_day(day):
    with clock.travel(timedelta(days=day)):
        return reminders.run()


def test_fr_08_simulated_fortnight(task, officer):
    runs = {day: run_on_day(day) for day in range(1, 17)}
    again = run_on_day(16)

    assert [day for day, result in runs.items() if result != (0, 0)] == [11, 15]
    assert (runs[11], runs[15], again) == ((1, 0), (0, 1), (0, 0))
    reminder, alert = mail.outbox
    assert reminder.to == [task.reviewer.email]
    assert alert.to == [officer.email] and "Soil" in alert.subject
    task.refresh_from_db()
    assert task.status == Status.OVERDUE


def test_a_failed_reminder_is_tried_again(task, monkeypatch):
    monkeypatch.setattr("notifications.emails.send", lambda *a: False)
    assert run_on_day(11) == (0, 0)
    monkeypatch.undo()

    assert run_on_day(12) == (1, 0)


def test_officer_is_alerted_even_if_a_late_submit_marked_it_first(task):
    with clock.travel(timedelta(days=15)):
        with pytest.raises(rules.RuleViolation):
            reviews.submit_review(
                task.reviewer, task.pk, merit=1, feasibility=1, impact=1, comment="x" * 50
            )
        assert reminders.run() == (0, 1)


def test_officer_replaces_an_overdue_reviewer(client, officer, proposal, task, make_user):
    client.force_login(officer)
    url = f"/api/assignments/{task.pk}/cancel"
    assert client.post(url).json()["error"] == "not_overdue"

    run_on_day(15)
    assert client.post(url).json()["status"] == "cancelled"

    other = make_user("other", department="OTHER")
    replacement = assignment.assign(officer, proposal.pk, other.pk)
    assert replacement.due_date == clock.today() + timedelta(days=14)


def test_command_runs_once(task):
    call_command("run_reminders", once=True)
