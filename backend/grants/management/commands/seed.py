"""Load seed-v1. Safe to run again: it only adds what is missing."""

from django.core.management.base import BaseCommand
from django.db import transaction
from django.test import override_settings

from grants import seed_data


class Command(BaseCommand):
    help = "Load invented development data (seed-v1)."

    def add_arguments(self, parser):
        parser.add_argument("--accounts-only", action="store_true")

    def handle(self, *args, accounts_only=False, **options):
        # No e-mail for invented history; the transaction commits inside the override.
        with override_settings(EMAIL_BACKEND="django.core.mail.backends.dummy.EmailBackend"):
            with transaction.atomic():
                seed_data.load_accounts()
                made = not accounts_only and seed_data.load_calls()
        self.stdout.write("Seeded accounts" + (" and calls." if made else "."))
