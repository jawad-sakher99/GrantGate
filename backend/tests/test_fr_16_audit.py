import pytest

import audit
from accounts.models import Department


@pytest.mark.django_db
def test_fr_16_entry_has_actor_action_target_and_time():
    department = Department.objects.create(code="D1", name="One")

    entry = audit.record(None, "department.created", department, {"code": "D1"})

    entry.refresh_from_db()
    assert (entry.actor, entry.action) == (None, "department.created")
    assert (entry.target_type, entry.target_id) == ("department", department.pk)
    assert entry.created_at is not None
