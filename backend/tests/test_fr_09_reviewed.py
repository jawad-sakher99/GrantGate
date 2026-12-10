import threading
from decimal import Decimal

import pytest
from django.db import connection

from grants import rules
from grants.models import State
from grants.services import assignment, reviews, screening, submission

pytestmark = pytest.mark.django_db


@pytest.fixture
def reviewed_by(make_user, officer, open_call):
    pi = make_user("pi", department="PI-DEPT")
    proposal = submission.submit(pi, open_call, title="T", abstract="A", requested_budget=1)
    screening.accept(officer, proposal.pk)
    reviewers = [make_user(f"r{n}", department="OTHER") for n in range(3)]
    tasks = [assignment.assign(officer, proposal.pk, r.pk) for r in reviewers]
    return proposal, list(zip(reviewers, tasks, strict=True))


def submit(user, task, merit, feasibility, impact):
    reviews.submit_review(
        user, task.pk, merit=merit, feasibility=feasibility, impact=impact, comment="x" * 50
    )


def test_ac_09_1_two_reviews_leave_it_under_review(reviewed_by):
    proposal, pairs = reviewed_by

    for user, task in pairs[:2]:
        submit(user, task, 7, 7, 7)

    proposal.refresh_from_db()
    assert (proposal.state, proposal.average) == (State.UNDER_REVIEW, None)


def test_ac_09_2_third_review_stores_the_average(reviewed_by):
    proposal, pairs = reviewed_by

    for (user, task), scores in zip(pairs, [(5, 6, 6), (6, 6, 6), (6, 6, 6)], strict=True):
        submit(user, task, *scores)

    proposal.refresh_from_db()
    assert (proposal.state, proposal.average) == (State.REVIEWED, Decimal("5.89"))


@pytest.mark.parametrize("total,average", [(54, "6.00"), (53, "5.89"), (52, "5.78")])
def test_average_rounds_to_two_decimals(total, average):
    scores = [6] * 8 + [total - 48]

    assert rules.average_score(scores) == Decimal(average)


@pytest.mark.django_db(transaction=True)
def test_the_last_two_reviews_at_the_same_moment(reviewed_by):
    proposal, pairs = reviewed_by
    submit(*pairs[0], 6, 6, 6)
    start = threading.Barrier(2)

    def run(user, task):
        start.wait()
        try:
            submit(user, task, 6, 6, 6)
        finally:
            connection.close()

    threads = [threading.Thread(target=run, args=pair) for pair in pairs[1:]]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    proposal.refresh_from_db()
    assert proposal.state == State.REVIEWED
