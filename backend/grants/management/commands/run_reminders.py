import logging
import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from grants import clock
from grants.services import reminders

log = logging.getLogger("grants.reminders")


class Command(BaseCommand):
    help = "Hourly reminder and overdue job."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="run one time and exit")

    def handle(self, *args, once=False, **options):
        while True:
            try:
                reminded, flagged = reminders.run()
                log.info(
                    "run_reminders %s reminders=%d overdue=%d",
                    clock.now().isoformat(),
                    reminded,
                    flagged,
                )
            except Exception:
                if once:
                    raise
                # for example the database restarting; the next hour tries again
                log.exception("run_reminders failed")
            if once:
                return
            time.sleep(3600)
            close_old_connections()  # the database may have dropped it meanwhile
