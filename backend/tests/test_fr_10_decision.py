import threading
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.db import IntegrityError, connection, transaction

from accounts.models import Role
from audit.models import AuditEntry
from grants import clock, rules
from grants.models import Proposal, State
from grants.services import decision, screening, submission

pytestmark = pytest.mark.django_db


@pytest.fixture
def dean(make_user):
    return make_user("dean", Role.DEAN)


@pytest.fixture
def reviewed(make_user, open_call):
    """reviewed(average, budget): a proposal with its reviews already in."""
    count = iter(range(100))

    def make(average, budget=500):
        n = next(count)
        pi = make_user(f"pi{n}", department="PI-DEPT")
        proposal = submission.submit(
            pi, open_call, title=f"P{n}", abstract="A", requested_budget=Decimal(budget)
        )
        Proposal.objects.filter(pk=proposal.pk).update(
            state=State.REVIEWED, average=Decimal(average)
        )
        proposal.refresh_from_db()
        return proposal

    return make


@pytest.fixture
def after_deadline(monkeypatch):
    """Call it once the proposals exist."""

    def move():
        later = clock.now() + timedelta(days=31)
        monkeypatch.setattr(clock, "now", lambda: later)

    return move


def post(client, user, call, awards=None):
    client.force_login(user)
    return client.post(
        f"/api/calls/{call.pk}/decision",
        {} if awards is None else {"awards": awards},
        content_type="application/json",
    )


def states(*proposals):
    for p in proposals:
        p.refresh_from_db()
    return [p.state for p in proposals]


def test_ac_10_1_average_6_is_awarded_and_5_9_declined(
    client, dean, open_call, reviewed, after_deadline
):
    six, below = reviewed("6.00"), reviewed("5.90")
    after_deadline()

    response = post(client, dean, open_call)

    assert response.status_code == 200
    assert states(six, below) == [State.AWARDED, State.DECLINED]
    assert (six.awarded_amount, below.awarded_amount) == (Decimal("500.00"), None)
    assert AuditEntry.objects.filter(action="call.decided").exists()


def test_ac_10_2_award_above_the_requested_budget_is_rejected(
    client, dean, open_call, reviewed, after_deadline
):
    proposal = reviewed("8.00", 500)
    after_deadline()

    response = post(client, dean, open_call, {str(proposal.pk): "500.01"})

    assert response.json()["error"] == "award_over_budget"
    assert states(proposal) == [State.REVIEWED]
    with pytest.raises(IntegrityError), transaction.atomic():
        Proposal.objects.filter(pk=proposal.pk).update(awarded_amount=501)


def test_ac_10_3_total_one_over_the_fund_rejects_the_whole_decision(
    client, dean, open_call, reviewed, after_deadline, django_capture_on_commit_callbacks
):
    open_call.total_fund = Decimal("1999")
    open_call.save(update_fields=["total_fund"])
    first, second = reviewed("9.00", 1000), reviewed("8.00", 1000)
    after_deadline()

    with django_capture_on_commit_callbacks(execute=True):
        response = post(client, dean, open_call, {str(second.pk): "1000"})

    assert response.json()["error"] == "over_fund"
    assert states(first, second) == [State.REVIEWED, State.REVIEWED]
    open_call.refresh_from_db()
    assert not open_call.decided and mail.outbox == []


def test_when_the_fund_runs_out_higher_averages_then_earlier_submissions_win(
    client, dean, open_call, reviewed, after_deadline
):
    open_call.total_fund = Decimal("1000")
    open_call.save(update_fields=["total_fund"])
    early_seven, late_seven = reviewed("7.00", 600), reviewed("7.00", 600)
    small, top = reviewed("6.00", 100), reviewed("9.00", 300)
    after_deadline()

    post(client, dean, open_call)

    # 300 (average 9) + 600 (the earlier 7) + 100: the later 7 does not fit.
    assert states(top, early_seven, late_seven, small) == [
        State.AWARDED,
        State.AWARDED,
        State.DECLINED,
        State.AWARDED,
    ]


def test_a_low_average_cannot_be_awarded_by_hand(client, dean, open_call, reviewed, after_deadline):
    low = reviewed("5.00")
    after_deadline()

    assert post(client, dean, open_call, {str(low.pk): "1"}).json()["error"] == "not_eligible"
    assert post(client, dean, open_call, {"999999": "1"}).json()["error"] == "not_reviewed"
    assert post(client, dean, open_call, {str(low.pk): "-1"}).status_code == 400


def test_ac_10_4_before_the_deadline_is_rejected(client, dean, open_call, reviewed):
    proposal = reviewed("8.00")

    response = post(client, dean, open_call)

    assert response.json()["error"] == "before_deadline"
    assert states(proposal) == [State.REVIEWED]


def test_ac_10_5_second_decision_is_rejected(client, dean, open_call, reviewed, after_deadline):
    proposal = reviewed("8.00")
    after_deadline()
    post(client, dean, open_call)

    response = post(client, dean, open_call, {str(proposal.pk): "0"})

    assert response.json()["error"] == "already_decided"
    assert states(proposal) == [State.AWARDED]


@pytest.mark.django_db(transaction=True)
def test_ac_10_5_concurrent_decisions_only_one_succeeds(dean, open_call, reviewed, after_deadline):
    proposal = reviewed("8.00")
    after_deadline()
    start = threading.Barrier(2)
    results = []

    def run(awards):
        start.wait()
        try:
            decision.decide(dean, open_call.pk, awards)
            results.append("ok")
        except rules.RuleViolation as violation:
            results.append(violation.code)
        finally:
            connection.close()

    threads = [
        threading.Thread(target=run, args=(awards,)) for awards in (None, {proposal.pk: 100})
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(results) == ["already_decided", "ok"]
    assert AuditEntry.objects.filter(action="call.decided").count() == 1
    assert AuditEntry.objects.filter(action="proposal.awarded").count() == 1


def test_ac_10_6_every_pi_is_notified(
    client, dean, open_call, reviewed, after_deadline, django_capture_on_commit_callbacks, officer
):
    winner, loser = reviewed("8.00"), reviewed("3.00")
    unscreened = submission.submit(
        loser.pi.__class__.objects.create_user(
            "late@grantgate.test",
            full_name="L",
            role=Role.RESEARCHER,
            department=loser.pi_department,
        ),
        open_call,
        title="Unscreened",
        abstract="A",
        requested_budget=1,
    )
    after_deadline()

    with django_capture_on_commit_callbacks(execute=True):
        post(client, dean, open_call)

    sent = {message.to[0]: message.body for message in mail.outbox}
    assert set(sent) == {winner.pi.email, loser.pi.email, unscreened.pi.email}
    assert "awarded 500.00" in sent[winner.pi.email]
    assert "declined" in sent[loser.pi.email]


def test_proposals_under_review_block_the_decision(
    client, dean, officer, open_call, make_user, after_deadline
):
    pi = make_user("pi", department="PI-DEPT")
    waiting = submission.submit(pi, open_call, title="W", abstract="A", requested_budget=1)
    screening.accept(officer, waiting.pk)
    after_deadline()

    assert post(client, dean, open_call).json()["error"] == "reviews_pending"
    client.force_login(dean)
    assert client.get(f"/api/calls/{open_call.pk}/decision").json()["still_under_review"] == ["W"]


def test_nothing_is_screened_after_the_decision(
    client, dean, officer, open_call, make_user, after_deadline
):
    pi = make_user("pi", department="PI-DEPT")
    leftover = submission.submit(pi, open_call, title="L", abstract="A", requested_budget=1)
    after_deadline()
    decision.decide(dean, open_call.pk)

    with pytest.raises(rules.RuleViolation, match="already been decided"):
        screening.accept(officer, leftover.pk)
