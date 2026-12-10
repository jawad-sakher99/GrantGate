import logging
import time

from django.core.management.base import BaseCommand

from grants import clock

log = logging.getLogger("grants.reminders")


class Command(BaseCommand):
    help = "Hourly reminder and overdue job."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="run one time and exit")

    def handle(self, *args, once=False, **options):
        while True:
            # Reminders arrive with FR-08; until then each run is only logged.
            log.info("run_reminders %s reminders=0 overdue=0", clock.now().isoformat())
            if once:
                return
            time.sleep(3600)
