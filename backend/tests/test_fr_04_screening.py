from datetime import timedelta
from decimal import Decimal

import pytest

from audit.models import AuditEntry
from grants import clock, rules
from grants.models import Proposal, State
from grants.services import submission

pytestmark = pytest.mark.django_db


@pytest.fixture
def pi(make_user):
    return make_user("pi")


@pytest.fixture
def proposal(pi, open_call):
    return submission.submit(
        pi, open_call, title="T", abstract="A", requested_budget=Decimal("500.00")
    )


def post(client, user, proposal, action, **body):
    client.force_login(user)
    return client.post(
        f"/api/proposals/{proposal.pk}/{action}", body, content_type="application/json"
    )


EDIT = {"title": "New", "abstract": "A", "requested_budget": "400.00"}


def test_ac_04_1_accept_moves_to_under_review(client, officer, proposal):
    response = post(client, officer, proposal, "accept")

    assert response.json()["state"] == "under_review"
    assert AuditEntry.objects.filter(action="proposal.accepted").exists()


def test_ac_04_2_return_needs_a_reason(client, officer, proposal):
    refused = post(client, officer, proposal, "return", reason="   ")
    assert refused.json()["error"] == "reason_required"
    proposal.refresh_from_db()
    assert proposal.state == State.SUBMITTED

    response = post(client, officer, proposal, "return", reason="Fix the budget")

    assert response.json()["state"] == "returned"
    assert response.json()["return_reason"] == "Fix the budget"


def test_ac_04_3_resubmit_before_the_deadline(client, officer, pi, proposal):
    post(client, officer, proposal, "return", reason="Fix")

    response = post(client, pi, proposal, "resubmit", **EDIT)

    assert response.json()["state"] == "submitted"
    assert response.json()["title"] == "New"
    assert response.json()["return_reason"] == ""


def test_ac_04_4_resubmit_after_the_deadline_is_rejected(
    client, officer, pi, proposal, monkeypatch
):
    post(client, officer, proposal, "return", reason="Fix")
    later = clock.now() + timedelta(days=31)
    monkeypatch.setattr(clock, "now", lambda: later)

    response = post(client, pi, proposal, "resubmit", **EDIT)

    assert response.json()["error"] == "call_closed"
    proposal.refresh_from_db()
    assert (proposal.state, proposal.title) == (State.RETURNED, "T")


@pytest.mark.parametrize("state", [s for s in State.values if s != State.SUBMITTED])
def test_ac_04_5_only_a_submitted_proposal_can_be_accepted(client, officer, proposal, state):
    Proposal.objects.filter(pk=proposal.pk).update(state=state)

    response = post(client, officer, proposal, "accept")

    assert response.status_code == 409
    proposal.refresh_from_db()
    assert proposal.state == state


def test_resubmit_keeps_the_rules_and_the_owner(client, officer, pi, proposal, make_user):
    post(client, officer, proposal, "return", reason="Fix")

    over = post(client, pi, proposal, "resubmit", **EDIT | {"requested_budget": "1001"})
    assert over.json()["error"] == "budget_over_cap"
    assert post(client, make_user("stranger"), proposal, "resubmit", **EDIT).status_code == 404


def test_a_coinvestigator_cannot_resubmit(client, officer, pi, open_call, make_user):
    co = make_user("co")
    shared = submission.submit(
        pi, open_call, title="T", abstract="A", requested_budget=1, coinvestigators=[co.pk]
    )
    post(client, officer, shared, "return", reason="Fix")

    assert post(client, co, shared, "resubmit", **EDIT).json()["error"] == "not_the_pi"


@pytest.mark.parametrize("state", State.values)
@pytest.mark.parametrize("target", State.values)
def test_only_the_listed_transitions_are_allowed(state, target):
    allowed = {
        ("submitted", "under_review"),
        ("submitted", "returned"),
        ("returned", "submitted"),
        ("under_review", "reviewed"),
        ("reviewed", "awarded"),
        ("reviewed", "declined"),
    }
    if (state, target) in allowed:
        rules.check_transition(state, target)
    else:
        with pytest.raises(rules.RuleViolation):
            rules.check_transition(state, target)
