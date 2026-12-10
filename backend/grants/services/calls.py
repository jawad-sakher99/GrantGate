from django.db import transaction

import audit
from grants import clock, config, rules
from grants.models import Call


@transaction.atomic
def open_call(actor, *, title, description="", deadline, budget_cap, total_fund):
    rules.check_new_call(deadline, budget_cap, total_fund, clock.today())
    snapshot = config.load_call_rules()
    version = snapshot.pop("version")
    call = Call.objects.create(
        title=title,
        description=description,
        deadline=deadline,
        budget_cap=budget_cap,
        total_fund=total_fund,
        created_by=actor,
        rules_version=version,
        **snapshot,
    )
    audit.record(actor, "call.opened", call, {"rules_version": version})
    return call
