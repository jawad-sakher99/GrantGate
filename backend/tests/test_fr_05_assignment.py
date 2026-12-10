import threading
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import IntegrityError, connection, transaction

from accounts.models import Role
from audit.models import AuditEntry
from grants import clock, rules
from grants.models import Assignment, State
from grants.services import assignment, screening, submission

pytestmark = pytest.mark.django_db


@pytest.fixture
def pi(make_user):
    return make_user("pi", department="PI-DEPT")


@pytest.fixture
def co(make_user):
    return make_user("co", department="CO-DEPT")


@pytest.fixture
def proposal(pi, co, open_call, officer):
    created = submission.submit(
        pi, open_call, title="T", abstract="A", requested_budget=500, coinvestigators=[co.pk]
    )
    return screening.accept(officer, created.pk)


@pytest.fixture
def reviewer(make_user):
    return make_user("reviewer", department="OTHER")


def assign(client, officer, proposal, user):
    client.force_login(officer)
    return client.post(
        f"/api/proposals/{proposal.pk}/assignments",
        {"reviewer": user.pk},
        content_type="application/json",
    )


def insert_directly(proposal, user, **changes):
    values = {
        "proposal": proposal,
        "reviewer": user,
        "pi_id": proposal.pi_id,
        "pi_department_id": proposal.pi_department_id,
        "reviewer_department_id": user.department_id,
        "assigned_at": clock.now(),
        "due_date": clock.today() + timedelta(days=14),
    }
    with transaction.atomic():
        return Assignment.objects.create(**values | changes)


def assert_refused_twice(client, officer, proposal, user, code):
    response = assign(client, officer, proposal, user)
    assert (response.status_code, response.json()["error"]) == (409, code)
    with pytest.raises(IntegrityError):
        insert_directly(proposal, user)
    assert not Assignment.objects.exists()


def test_ac_05_1_pi_cannot_review(client, officer, proposal, pi):
    assert_refused_twice(client, officer, proposal, pi, "reviewer_is_pi")


def test_ac_05_2_coinvestigator_cannot_review(client, officer, proposal, co):
    assert_refused_twice(client, officer, proposal, co, "reviewer_is_coinvestigator")


def test_ac_05_3_same_department_cannot_review(client, officer, proposal, make_user):
    colleague = make_user("colleague", department="PI-DEPT")

    assert_refused_twice(client, officer, proposal, colleague, "same_department")


def test_direct_insert_cannot_lie_about_the_copied_columns(proposal, make_user, reviewer):
    colleague = make_user("colleague", department="PI-DEPT")

    with pytest.raises(IntegrityError):
        insert_directly(proposal, colleague, reviewer_department_id=reviewer.department_id)
    with pytest.raises(IntegrityError):
        insert_directly(proposal, colleague, pi_department_id=reviewer.department_id)


def other_proposals(count, open_call, officer, make_user):
    for n in range(count):
        pi = make_user(f"other-pi{n}", department="PI-DEPT")
        created = submission.submit(pi, open_call, title=f"P{n}", abstract="A", requested_budget=1)
        yield screening.accept(officer, created.pk)


def test_ac_05_4_reviewer_with_5_is_rejected(
    client, officer, proposal, reviewer, open_call, make_user
):
    extra = list(other_proposals(5, open_call, officer, make_user))
    for p in extra[:4]:
        assignment.assign(officer, p.pk, reviewer.pk)

    assert assign(client, officer, extra[4], reviewer).status_code == 201  # the 5th
    response = assign(client, officer, proposal, reviewer)  # the 6th

    assert response.json()["error"] == "load_limit"
    assert Assignment.objects.filter(reviewer=reviewer).count() == 5


def test_ac_05_5_fourth_reviewer_is_rejected(client, officer, proposal, make_user):
    four = [make_user(f"r{n}", department="OTHER") for n in range(4)]
    for user in four[:3]:
        assert assign(client, officer, proposal, user).status_code == 201

    response = assign(client, officer, proposal, four[3])

    assert response.json()["error"] == "enough_reviewers"
    assert proposal.assignments.count() == 3


def test_ac_05_6_due_date_is_14_days_after_assignment(client, officer, proposal, reviewer):
    response = assign(client, officer, proposal, reviewer)

    assert response.json()["due_date"] == str(clock.today() + timedelta(days=14))
    assert AuditEntry.objects.filter(action="assignment.created").exists()


def test_only_under_review_proposals_get_reviewers(client, officer, proposal, reviewer):
    type(proposal).objects.filter(pk=proposal.pk).update(state=State.SUBMITTED)

    assert assign(client, officer, proposal, reviewer).json()["error"] == "invalid_state"


def test_reviewer_must_be_a_researcher(client, officer, proposal, make_user):
    dean = make_user("dean", Role.DEAN, "OTHER")

    assert assign(client, officer, proposal, dean).json()["error"] == "unknown_reviewer"


def test_candidates_explain_why_someone_is_excluded(
    client, officer, proposal, pi, co, reviewer, make_user
):
    make_user("colleague", department="PI-DEPT")
    assignment.assign(officer, proposal.pk, reviewer.pk)
    client.force_login(officer)

    body = client.get(f"/api/proposals/{proposal.pk}/candidates").json()

    reasons = {c["full_name"]: c["reason"] for c in body["candidates"]}
    assert reasons == {
        "pi": "is the PI",
        "co": "co-investigator",
        "colleague": "same department as PI",
        "reviewer": "already assigned",
    }
    assert [a["reviewer"] for a in body["assignments"]] == ["reviewer"]


def test_nfr_05_assigned_reviewer_sees_the_proposal_and_the_pi_sees_no_reviewer(
    client, officer, proposal, pi, reviewer
):
    client.force_login(reviewer)
    assert client.get(f"/api/proposals/{proposal.pk}").status_code == 404

    assignment.assign(officer, proposal.pk, reviewer.pk)

    assert client.get(f"/api/proposals/{proposal.pk}").status_code == 200
    client.force_login(pi)
    text = client.get(f"/api/proposals/{proposal.pk}").content.decode()
    assert reviewer.email not in text and reviewer.full_name not in text
    assert client.get(f"/api/proposals/{proposal.pk}/candidates").status_code == 403


@pytest.mark.django_db(transaction=True)
def test_two_officers_cannot_push_a_reviewer_over_the_limit(
    officer, proposal, reviewer, open_call, make_user
):
    open_call.load_limit = 1
    open_call.save(update_fields=["load_limit"])
    targets = [proposal, *other_proposals(1, open_call, officer, make_user)]
    start = threading.Barrier(2)
    results = []

    def run(pk):
        start.wait()
        try:
            assignment.assign(officer, pk, reviewer.pk)
            results.append("ok")
        except rules.RuleViolation as violation:
            results.append(violation.code)
        finally:
            connection.close()

    threads = [threading.Thread(target=run, args=(p.pk,)) for p in targets]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(results) == ["load_limit", "ok"]
    assert Decimal(Assignment.objects.count()) == 1
