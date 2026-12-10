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
