"""Load invented development data. Safe to run again."""

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Department, Role, User

# (name, role, department number); the same accounts exist in the Keycloak realm.
USERS = [
    ("officer1", Role.OFFICER, 1),
    ("dean1", Role.DEAN, 2),
    ("admin1", Role.ADMIN, None),
    ("researcher001", Role.RESEARCHER, 3),
    ("researcher002", Role.RESEARCHER, 4),
    ("researcher003", Role.RESEARCHER, 5),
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
        self.stdout.write(f"Seeded {len(departments)} departments, {len(USERS)} users.")
