import pytest
from django.core import mail

from grants import rules
from grants.services import assignment, screening, submission

pytestmark = pytest.mark.django_db


@pytest.fixture
def proposal(make_user, officer, open_call):
    pi = make_user("pi", department="PI-DEPT")
    created = submission.submit(pi, open_call, title="Soil", abstract="A", requested_budget=1)
    return screening.accept(officer, created.pk)


def test_fr_14_reviewer_gets_title_and_due_date(
    proposal, officer, make_user, django_capture_on_commit_callbacks
):
    reviewer = make_user("r", department="OTHER")

    with django_capture_on_commit_callbacks(execute=True):
        task = assignment.assign(officer, proposal.pk, reviewer.pk)

    [message] = mail.outbox
    assert message.to == [reviewer.email]
    assert "Soil" in message.subject
    assert str(task.due_date) in message.body


def test_a_refused_assignment_sends_nothing(
    proposal, officer, make_user, django_capture_on_commit_callbacks
):
    colleague = make_user("c", department="PI-DEPT")

    with django_capture_on_commit_callbacks(execute=True), pytest.raises(rules.RuleViolation):
        assignment.assign(officer, proposal.pk, colleague.pk)

    assert mail.outbox == []


def test_a_mail_failure_keeps_the_assignment_and_logs_no_address(
    proposal, officer, make_user, django_capture_on_commit_callbacks, monkeypatch, caplog
):
    reviewer = make_user("r", department="OTHER")

    def broken(*args, **kwargs):
        raise ConnectionError(f"refused for {reviewer.email}")

    monkeypatch.setattr("notifications.emails.send_mail", broken)
    with django_capture_on_commit_callbacks(execute=True):
        task = assignment.assign(officer, proposal.pk, reviewer.pk)

    assert task.pk
    assert "ConnectionError" in caplog.text and reviewer.email not in caplog.text
