import json
from collections import Counter
from decimal import Decimal

import pytest
from django.conf import settings
from django.core import mail
from django.core.management import call_command
from django.db.models import Count, Sum

from accounts.models import Department, Role, User
from grants.management.commands.export_realm import realm
from grants.models import Assignment, Call, Proposal, State

pytestmark = pytest.mark.django_db


def test_seed_v1_has_the_planned_volumes_and_boundary_cases():
    call_command("seed")
    call_command("seed")  # running again adds nothing

    assert Department.objects.count() == 25
    roles = Counter(User.objects.values_list("role", flat=True))
    assert roles == {Role.RESEARCHER: 200, Role.OFFICER: 3, Role.DEAN: 1, Role.ADMIN: 1}
    assert Call.objects.count() == 3
    assert Proposal.objects.count() == 150
    states = set(Proposal.objects.values_list("state", flat=True))
    assert states == set(State.values) - {State.AWARDED, State.DECLINED}

    assert Proposal.objects.filter(requested_budget=Decimal("10000")).exists()
    assert Proposal.objects.annotate(n=Count("coinvestigators")).filter(n=5).exists()
    loads = Assignment.objects.values("proposal__call", "reviewer").annotate(n=Count("id"))
    assert 4 in {row["n"] for row in loads}
    assert max(row["n"] for row in loads) <= 5

    ready = Call.objects.get(title="Seed call: ready to decide")
    reviewed = ready.proposals.filter(state=State.REVIEWED)
    assert {Decimal("6.00"), Decimal("5.89")} <= set(reviewed.values_list("average", flat=True))
    eligible = reviewed.filter(average__gte=ready.min_average)
    assert eligible.aggregate(total=Sum("requested_budget"))["total"] == ready.total_fund + 1
    assert not ready.proposals.filter(state=State.UNDER_REVIEW).exists()
    assert mail.outbox == []


def test_realm_file_matches_the_seed_accounts():
    path = settings.BASE_DIR.parent / "infra" / "keycloak" / "grantgate-realm.json"

    assert json.loads(path.read_text(encoding="utf-8")) == realm()
