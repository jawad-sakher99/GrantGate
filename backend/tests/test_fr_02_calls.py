from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import IntegrityError

from audit.models import AuditEntry
from grants import clock
from grants.models import Call

pytestmark = pytest.mark.django_db


def post_call(client, officer, **changes):
    client.force_login(officer)
    body = {
        "title": "Call",
        "deadline": str(clock.today() + timedelta(days=10)),
        "budget_cap": "1000.00",
        "total_fund": "5000.00",
    }
    return client.post("/api/calls", body | changes, content_type="application/json")


@pytest.mark.parametrize("days", [-1, 0])
def test_ac_02_1_past_deadline_is_rejected(client, officer, days):
    response = post_call(client, officer, deadline=str(clock.today() + timedelta(days=days)))

    assert response.status_code == 400
    assert response.json()["error"] == "deadline_not_future"
    assert not Call.objects.exists()


def test_ac_02_2_fund_one_below_cap_is_rejected(client, officer):
    response = post_call(client, officer, total_fund="999.00")

    assert response.status_code == 400
    assert response.json()["message"]
    assert not Call.objects.exists()


def test_ac_02_3_fund_equal_to_cap_creates_the_call(client, officer):
    response = post_call(client, officer, total_fund="1000.00")

    assert response.status_code == 201
    call = Call.objects.get()
    assert (call.load_limit, call.review_days, call.rules_version) == (5, 14, "rules-v1")
    assert call.min_average == Decimal("6")
    assert AuditEntry.objects.get().action == "call.opened"


def test_zero_cap_and_missing_fields_are_rejected(client, officer):
    assert post_call(client, officer, budget_cap="0").json()["error"] == "cap_not_positive"
    response = post_call(client, officer, title="")
    assert response.status_code == 400
    assert "title" in response.json()["message"]


def test_database_also_refuses_a_fund_below_the_cap(open_call):
    with pytest.raises(IntegrityError):
        Call.objects.filter(pk=open_call.pk).update(total_fund=1)


def test_writes_need_the_csrf_token(officer):
    from django.test import Client

    client = Client(enforce_csrf_checks=True)
    client.force_login(officer)

    assert client.post("/api/calls", {}).status_code == 403
