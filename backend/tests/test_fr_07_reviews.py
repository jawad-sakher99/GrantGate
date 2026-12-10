from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction

from audit.models import AuditEntry
from grants import clock
from grants.models import Assignment, Status
from grants.services import assignment, screening, submission

pytestmark = pytest.mark.django_db

COMMENT = "x" * 50


@pytest.fixture
def reviewer(make_user):
    return make_user("reviewer", department="OTHER")


@pytest.fixture
def task(make_user, officer, open_call, reviewer):
    pi = make_user("pi", department="PI-DEPT")
    proposal = submission.submit(pi, open_call, title="T", abstract="A", requested_budget=1)
    screening.accept(officer, proposal.pk)
    return assignment.assign(officer, proposal.pk, reviewer.pk)


def put(client, user, task, **changes):
    client.force_login(user)
    body = {"merit": 7, "feasibility": 8, "impact": 9, "comment": COMMENT}
    return client.put(
        f"/api/assignments/{task.pk}/review", body | changes, content_type="application/json"
    )


def test_ac_07_1_valid_review_before_the_due_date_is_accepted(client, reviewer, task, monkeypatch):
    on_the_due_date = clock.now() + timedelta(days=14)
    monkeypatch.setattr(clock, "now", lambda: on_the_due_date)

    response = put(client, reviewer, task)

    assert response.status_code == 200
    assert response.json()["status"] == "submitted"
    assert AuditEntry.objects.filter(action="review.submitted").exists()


@pytest.mark.parametrize("field", ["merit", "feasibility", "impact"])
@pytest.mark.parametrize("score", [0, 11])
def test_ac_07_2_score_outside_1_to_10_is_rejected(client, reviewer, task, field, score):
    response = put(client, reviewer, task, **{field: score})

    assert response.json()["error"] == "score_out_of_range"
    with pytest.raises(IntegrityError), transaction.atomic():
        Assignment.objects.filter(pk=task.pk).update(**{field: score})


@pytest.mark.parametrize("comment", ["x" * 49, "x" * 49 + "      "])
def test_ac_07_3_comment_of_49_characters_is_rejected(client, reviewer, task, comment):
    response = put(client, reviewer, task, comment=comment)

    assert response.json()["error"] == "comment_too_short"
    with pytest.raises(IntegrityError), transaction.atomic():
        Assignment.objects.filter(pk=task.pk).update(
            status=Status.SUBMITTED, merit=1, feasibility=1, impact=1, comment="x" * 49
        )


def test_ac_07_4_late_review_is_rejected_and_marked_overdue(client, reviewer, task, monkeypatch):
    later = clock.now() + timedelta(days=15)
    monkeypatch.setattr(clock, "now", lambda: later)

    response = put(client, reviewer, task)

    assert response.json()["error"] == "overdue"
    task.refresh_from_db()
    assert (task.status, task.merit) == (Status.OVERDUE, None)
    assert put(client, reviewer, task).json()["error"] == "overdue"


def test_ac_07_5_another_user_gets_403(client, task, make_user, officer):
    for user in (make_user("other", department="OTHER"), officer):
        client.force_login(user)
        assert client.get(f"/api/assignments/{task.pk}/review").status_code == 403
        assert put(client, user, task).status_code == 403


def test_a_submitted_review_cannot_be_changed(client, reviewer, task):
    put(client, reviewer, task)

    assert put(client, reviewer, task, merit=1).json()["error"] == "not_open"


def test_reviewer_lists_only_their_own_assignments(client, reviewer, task, make_user):
    client.force_login(reviewer)
    mine = client.get("/api/assignments").json()
    assert [a["proposal_title"] for a in mine] == ["T"]

    client.force_login(make_user("other", department="OTHER"))
    assert client.get("/api/assignments").json() == []
    assert client.get("/api/assignments/999999/review").status_code == 404
