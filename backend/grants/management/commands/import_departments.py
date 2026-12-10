from pathlib import Path

from django.core.management.base import BaseCommand

from grants.services import imports


class Command(BaseCommand):
    help = "Import departments from the HR directory CSV."

    def add_arguments(self, parser):
        parser.add_argument("csv_file", type=Path)

    def handle(self, *args, csv_file, **options):
        result = imports.import_departments(None, csv_file.read_text(encoding="utf-8-sig"))
        for row in result["skipped"]:
            self.stdout.write(f"line {row['line']}: {row['reason']}")
        self.stdout.write(
            f"users updated: {result['updated_users']}, "
            f"departments changed: {result['changed_departments']}, "
            f"rows skipped: {len(result['skipped'])}"
        )
