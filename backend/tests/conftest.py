from datetime import timedelta
from decimal import Decimal

import pytest

from accounts.models import Department, Role, User
from grants import clock
from grants.services import calls as call_service


@pytest.fixture
def make_user(db):
    def make(name, role=Role.RESEARCHER, department="D1"):
        dept, _ = Department.objects.get_or_create(code=department, defaults={"name": department})
        return User.objects.create_user(
            f"{name}@grantgate.test", full_name=name, role=role, department=dept
        )

    return make


@pytest.fixture
def officer(make_user):
    return make_user("officer", Role.OFFICER)


@pytest.fixture
def open_call(officer):
    return call_service.open_call(
        officer,
        title="Call",
        deadline=clock.today() + timedelta(days=30),
        budget_cap=Decimal("1000.00"),
        total_fund=Decimal("5000.00"),
    )
