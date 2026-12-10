"""Pure rule checks: values in, RuleViolation out. No database access."""


class RuleViolation(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def check_new_call(deadline, budget_cap, total_fund, today):
    if deadline <= today:
        raise RuleViolation("deadline_not_future", "The deadline must be after today.")
    if budget_cap <= 0:
        raise RuleViolation("cap_not_positive", "The budget cap must be more than zero.")
    if total_fund < budget_cap:
        raise RuleViolation("fund_below_cap", "The total fund cannot be less than the budget cap.")


def check_call_open(deadline, decided, today):
    if decided or today > deadline:
        raise RuleViolation("call_closed", "This call is closed.", 409)


def check_budget(requested, cap):
    if requested <= 0:
        raise RuleViolation("budget_not_positive", "The budget must be more than zero.")
    if requested > cap:
        raise RuleViolation("budget_over_cap", f"The budget cannot be more than the cap of {cap}.")


def check_coinvestigators(pi_id, ids, maximum):
    if len(ids) != len(set(ids)):
        raise RuleViolation("duplicate_coinvestigator", "A co-investigator is listed twice.")
    if pi_id in ids:
        raise RuleViolation("pi_as_coinvestigator", "The PI cannot also be a co-investigator.")
    if len(ids) > maximum:
        raise RuleViolation(
            "too_many_coinvestigators", f"At most {maximum} co-investigators are allowed."
        )
