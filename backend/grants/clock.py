"""The only source of "now" for rules, so tests can move time."""

from contextlib import contextmanager
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone

AMMAN = ZoneInfo("Asia/Amman")


_offset = timedelta()


def now() -> datetime:
    return (timezone.now() + _offset).astimezone(AMMAN)


@contextmanager
def travel(delta: timedelta):
    """Move the clock for the seed command and tests. Never used while serving requests."""
    global _offset
    previous, _offset = _offset, delta
    try:
        yield
    finally:
        _offset = previous


def today() -> date:
    return now().date()
