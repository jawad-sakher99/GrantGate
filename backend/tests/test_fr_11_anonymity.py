import json
import logging
from datetime import timedelta

import pytest
from django.db import connection

from accounts.models import Role
from grants import clock
from grants.services import assignment, decision, reviews, screening, submission

from .test_access import ENDPOINTS

pytestmark = pytest.mark.django_db


@pytest.fixture
def case(make_user, officer, open_call):
    """A reviewed proposal; the reviewers have names that are easy to search for."""
    pi = make_user("pi", department="PI-DEPT")
    proposal = submission.submit(pi, open_call, title="T", abstract="A", requested_budget=1)
    screening.accept(officer, proposal.pk)
    reviewers = [make_user(f"zzreviewer{n}", department="ZZ-SECRET-DEPT") for n in range(3)]
    for number, reviewer in enumerate(reviewers):
        task = assignment.assign(officer, proposal.pk, reviewer.pk)
        reviews.submit_review(
            reviewer, task.pk, merit=7, feasibility=8, impact=9, comment=f"{number}" * 50
        )
    return pi, proposal, reviewers


def decide(make_user, call):
    with clock.travel(timedelta(days=31)):
        decision.decide(make_user("dean", Role.DEAN), call.pk)


def read(client, pi, proposal):
    client.force_login(pi)
    return client.get(f"/api/proposals/{proposal.pk}/reviews")


def test_ac_11_1_pi_gets_only_scores_and_comments(client, case, make_user, open_call):
    pi, proposal, _ = case
    decide(make_user, open_call)

    body = read(client, pi, proposal).json()

    assert [r["review_number"] for r in body] == [1, 2, 3]
    assert set(body[0]) == {"review_number", "merit", "feasibility", "impact", "comment"}
    assert [r["comment"][0] for r in body] == ["0", "1", "2"]  # in order of submission


def test_ac_11_2_refused_before_the_decision(client, case):
    pi, proposal, _ = case

    response = read(client, pi, proposal)

    assert response.status_code == 409
    assert "merit" not in response.content.decode()


def test_ac_11_3_nothing_a_pi_can_reach_names_a_reviewer(
    client, case, make_user, open_call, caplog
):
    pi, proposal, reviewers = case
    decide(make_user, open_call)
    client.force_login(pi)
    ids = {"proposals": proposal.pk, "calls": open_call.pk, "assignments": 0}
    secrets = [value for r in reviewers for value in (r.email, r.full_name)]
    secrets.append("ZZ-SECRET-DEPT")

    caplog.set_level(logging.DEBUG)
    seen = 0
    for method, url, allowed in ENDPOINTS:
        # The researcher directory (for choosing co-investigators) lists everyone alike.
        if method != "get" or url == "/api/researchers":
            continue
        parts = url.split("/")
        if "1" in parts:
            parts[parts.index("1")] = str(ids[parts[2]])
        response = client.get("/".join(parts))
        text = response.content.decode()
        seen += response.status_code == 200
        assert not [s for s in secrets if s in text], url
        assert '"reviewer"' not in text and "reviewer_id" not in text, url
        assert allowed is None or Role.RESEARCHER in allowed or response.status_code == 403

    assert seen >= 5
    assert not [s for s in secrets if s in caplog.text]
    assert json.loads(read(client, pi, proposal).content)


def test_the_database_view_has_no_reviewer_columns():
    with connection.cursor() as cursor:
        columns = [
            c.name for c in connection.introspection.get_table_description(cursor, "pi_review_view")
        ]

    assert columns == ["proposal_id", "review_number", "merit", "feasibility", "impact", "comment"]


def test_only_the_pi_reads_them(client, case, make_user, open_call):
    _, proposal, reviewers = case
    decide(make_user, open_call)

    assert read(client, reviewers[0], proposal).json()["error"] == "not_the_pi"
    assert read(client, make_user("stranger"), proposal).status_code == 404
