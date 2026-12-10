"""The only source of "now" for rules, so tests can move time."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from django.utils import timezone

AMMAN = ZoneInfo("Asia/Amman")


def now() -> datetime:
    return timezone.now().astimezone(AMMAN)


def today() -> date:
    return now().date()
