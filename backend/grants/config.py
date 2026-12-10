"""Call rules from config/call_rules.json. A Call copies them when it is created."""

import json

from django.conf import settings


def load_call_rules() -> dict:
    return json.loads(settings.CALL_RULES_PATH.read_text(encoding="utf-8"))
