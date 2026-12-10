from datetime import timedelta
from decimal import Decimal

import pytest

from accounts.models import Role
from audit.models import AuditEntry
from grants import clock
from grants.models import Proposal

pytestmark = pytest.mark.django_db


@pytest.fixture
def pi(make_user):
    return make_user("pi")


def submit(client, user, call, **changes):
    client.force_login(user)
    body = {"title": "T", "abstract": "A", "requested_budget": "500.00", "coinvestigators": []}
    return client.post(
        f"/api/calls/{call.pk}/proposals", body | changes, content_type="application/json"
    )


def test_ac_03_1_budget_equal_to_cap_is_submitted(client, pi, open_call):
    response = submit(client, pi, open_call, requested_budget=str(open_call.budget_cap))

    assert response.status_code == 201
    assert response.json()["state"] == "submitted"
    assert Proposal.objects.get().pi_department == pi.department
    assert AuditEntry.objects.filter(action="proposal.submitted").exists()


def test_ac_03_2_budget_one_above_cap_is_rejected(client, pi, open_call):
    response = submit(client, pi, open_call, requested_budget=str(open_call.budget_cap + 1))

    assert response.json()["error"] == "budget_over_cap"
    assert not Proposal.objects.exists()


@pytest.fixture
def six(make_user):
    return [make_user(f"co{n}").pk for n in range(6)]


def test_ac_03_3_five_coinvestigators_are_accepted(client, pi, open_call, six):
    response = submit(client, pi, open_call, coinvestigators=six[:5])

    assert response.status_code == 201
    assert len(response.json()["coinvestigators"]) == 5


def test_ac_03_4_six_coinvestigators_are_rejected(client, pi, open_call, six):
    response = submit(client, pi, open_call, coinvestigators=six)

    assert response.json()["error"] == "too_many_coinvestigators"
    assert not Proposal.objects.exists()


def test_ac_03_5_after_the_deadline_nothing_is_created(client, pi, open_call, monkeypatch):
    later = clock.now() + timedelta(days=31)
    monkeypatch.setattr(clock, "now", lambda: later)

    response = submit(client, pi, open_call)

    assert response.status_code == 409
    assert not Proposal.objects.exists()


def test_the_deadline_day_itself_is_still_open(client, pi, open_call, monkeypatch):
    last_day = clock.now() + timedelta(days=30)
    monkeypatch.setattr(clock, "now", lambda: last_day)

    assert submit(client, pi, open_call).status_code == 201


def test_ac_03_6_second_proposal_in_the_call_is_rejected(client, pi, open_call):
    submit(client, pi, open_call)

    response = submit(client, pi, open_call)

    assert response.status_code == 409
    assert response.json()["error"] == "already_submitted"
    assert Proposal.objects.count() == 1


def test_bad_coinvestigators_and_budget_are_rejected(client, pi, open_call, make_user):
    other = make_user("co")
    dean = make_user("dean", Role.DEAN)
    for changes, error in [
        ({"coinvestigators": [pi.pk]}, "pi_as_coinvestigator"),
        ({"coinvestigators": [other.pk, other.pk]}, "duplicate_coinvestigator"),
        ({"coinvestigators": [dean.pk]}, "unknown_coinvestigator"),
        ({"coinvestigators": [999999]}, "unknown_coinvestigator"),
        ({"requested_budget": "0"}, "budget_not_positive"),
    ]:
        assert submit(client, pi, open_call, **changes).json()["error"] == error
    assert not Proposal.objects.exists()


def test_nfr_05_only_the_team_and_staff_see_a_proposal(client, pi, open_call, make_user):
    co, stranger = make_user("co"), make_user("stranger")
    admin = make_user("admin", Role.ADMIN)
    pk = submit(client, pi, open_call, coinvestigators=[co.pk]).json()["id"]

    for user, status, count in [(co, 200, 1), (stranger, 404, 0), (admin, 404, 0)]:
        client.force_login(user)
        assert client.get(f"/api/proposals/{pk}").status_code == status
        assert len(client.get("/api/proposals").json()) == count
    client.force_login(co)
    assert client.get("/api/proposals?mine=1").json() == []


def test_seed_budget_decimal_is_kept_exact(client, pi, open_call):
    submit(client, pi, open_call, requested_budget="999.99")

    assert Proposal.objects.get().requested_budget == Decimal("999.99")
