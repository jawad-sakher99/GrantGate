"""Load invented development data. Safe to run again."""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Department, Role, User
from grants import clock
from grants.models import Call
from grants.services import calls

# (name, role, department number); the same accounts exist in the Keycloak realm.
USERS = [
    ("officer1", Role.OFFICER, 1),
    ("dean1", Role.DEAN, 2),
    ("admin1", Role.ADMIN, None),
    ("researcher001", Role.RESEARCHER, 3),
    ("researcher002", Role.RESEARCHER, 4),
    ("researcher003", Role.RESEARCHER, 5),
    ("researcher004", Role.RESEARCHER, 6),
    ("researcher005", Role.RESEARCHER, 7),
    ("researcher006", Role.RESEARCHER, 8),
    ("researcher007", Role.RESEARCHER, 9),
    ("researcher008", Role.RESEARCHER, 10),
]


class Command(BaseCommand):
    help = "Load seed data (skeleton of seed-v1)."

    @transaction.atomic
    def handle(self, *args, **options):
        departments = {
            n: Department.objects.update_or_create(
                code=f"D{n:02}", defaults={"name": f"Department {n:02}"}
            )[0]
            for n in range(1, 26)
        }
        for name, role, number in USERS:
            email = f"{name}@grantgate.test"
            if not User.objects.filter(email=email).exists():
                User.objects.create_user(
                    email,
                    full_name=name.capitalize(),
                    role=role,
                    department=departments.get(number),
                )
        if not Call.objects.exists():
            calls.open_call(
                User.objects.get(email="officer1@grantgate.test"),
                title="Seed research call",
                deadline=clock.today() + timedelta(days=30),
                budget_cap=10000,
                total_fund=50000,
            )
        self.stdout.write(f"Seeded {len(departments)} departments, {len(USERS)} users.")
