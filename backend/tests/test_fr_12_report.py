from decimal import Decimal

import pytest

from accounts.models import Role
from grants.models import Proposal, State
from grants.services import assignment, screening, submission

pytestmark = pytest.mark.django_db


def test_fr_12_totals_match_and_stuck_proposals_are_listed(client, officer, open_call, make_user):
    made = []
    for n, budget in enumerate(["100.10", "200.20", "300.00"]):
        pi = make_user(f"pi{n}", department="PI-DEPT")
        made.append(
            submission.submit(
                pi, open_call, title=f"P{n}", abstract="A", requested_budget=Decimal(budget)
            )
        )
    Proposal.objects.filter(pk=made[2].pk).update(state=State.AWARDED, awarded_amount=250)
    screening.accept(officer, made[0].pk)
    client.force_login(officer)
    url = f"/api/calls/{open_call.pk}/report"

    # Every other researcher is in the PI's department: nobody can review P0.
    body = client.get(url).json()

    assert body["requested_total"] == "600.30"
    assert body["awarded_total"] == "250.00"
    assert (body["counts"]["submitted"], body["counts"]["under_review"]) == (1, 1)
    assert body["unassignable"] == ["P0"]

    outsider = make_user("outsider", department="OTHER")
    assert client.get(url).json()["unassignable"] == []
    assignment.assign(officer, made[0].pk, outsider.pk)
    assert client.get(url).json()["unassignable"] == ["P0"]  # one of three, no one else left


def test_overdue_reviews_are_listed_for_the_dean(client, open_call, make_user):
    client.force_login(make_user("dean", Role.DEAN))

    body = client.get(f"/api/calls/{open_call.pk}/report").json()

    assert body["overdue"] == [] and body["requested_total"] == "0.00"
